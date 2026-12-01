"""Treina a CNN (ResNet50) com divisao por objeto, sem vazamento entre treino e teste.

O dataset tem varias fotos do mesmo objeto (angulos diferentes). Na divisao
aleatoria da Parte 3, fotos do mesmo objeto caem no treino e no teste, e a
acuracia sai inflada. Aqui:

1. Agrupa as fotos por objeto, juntando dois sinais:
   - embeddings da ResNet50 (ImageNet), clustering aglomerativo por classe
     (cosseno, average, limiar 0.30);
   - numeracao do arquivo: fotos da mesma classe com numero ate +-2 de distancia
     (Plastic_250 e Plastic_251) costumam ser o mesmo objeto em sequencia. So junta
     se tambem forem parecidas (cosseno >= 0.75): a numeracao e densa e, sozinha,
     encadearia a classe inteira num grupo so.
   Agrupar demais e seguro (so deixa o teste mais dificil); agrupar de menos vazaria.
2. Divide por grupo, estratificado por classe: teste ~20%, validacao ~15% do resto.
   O melhor checkpoint e escolhido pela validacao; o teste so e usado no final.
3. Mesmo modelo e hiperparametros da Parte 3, registrando tambem a acuracia de treino.

Saidas:
  dados_processados/grupos.csv           caminho, classe, grupo, conjunto
  modelos/cnn_plastic_grupos.pth         melhor checkpoint (por val_acc)
  modelos/cnn_grupos_resultado.json      historico por epoca + previsoes no teste

Uso: python scripts/treinar_cnn_grupos.py  (na raiz do repo)
"""
import json
from pathlib import Path

import numpy as np
import pandas as pd
import torch
import torch.nn as nn
import torch.optim as optim
import torchvision.models as models
from PIL import Image
from sklearn.cluster import AgglomerativeClustering
from sklearn.metrics import accuracy_score, f1_score, classification_report
from sklearn.model_selection import StratifiedGroupKFold
from torch.utils.data import DataLoader, Dataset
from torchvision.transforms import Compose, Resize, RandomHorizontalFlip, RandomRotation, ToTensor, Normalize

# --- Pastas ---
RAIZ = Path(__file__).resolve().parent.parent
DATASET = RAIZ / "dataset"
MODELOS = RAIZ / "modelos"
CLASSES = ["HDPE", "PET", "PP"]  # nomes das pastas do dataset (HDPE = PEAD)

# --- Agrupamento por objeto ---
LIMIAR = 0.30  # quão diferentes duas fotos podem ser e ainda contar como o mesmo objeto
VIZINHANCA = 2  # distância máxima entre números de arquivo para considerar "em sequência"
SIM_SEQUENCIA = 0.75  # semelhança mínima para juntar fotos em sequência

# --- Treino ---
SEED = 42  # semente fixa: o resultado sai igual toda vez que roda
EPOCHS, BATCH_SIZE, LR = 20, 16, 0.001  # voltas no dataset, fotos por passo, taxa de aprendizado
DEVICE = "cuda" if torch.cuda.is_available() else "cpu"  # usa placa de vídeo se tiver

# Transformações das imagens. No treino, espelha e gira um pouco para o modelo
# ver variações (aumento de dados). Na avaliação, só redimensiona.
NORM = Normalize(mean=[0.485, 0.456, 0.406], std=[0.229, 0.224, 0.225])
TF_TREINO = Compose([Resize((224, 224)), RandomHorizontalFlip(0.5), RandomRotation(10), ToTensor(), NORM])
TF_AVAL = Compose([Resize((224, 224)), ToTensor(), NORM])


def listar_imagens():
    """Lista todas as fotos do dataset e a classe de cada uma (0, 1 ou 2)."""
    caminhos, rotulos = [], []
    for i, c in enumerate(CLASSES):
        for p in sorted((DATASET / c).glob("*.jpg")) + sorted((DATASET / c).glob("*.png")):
            caminhos.append(p)
            rotulos.append(i)
    return caminhos, np.array(rotulos)


@torch.no_grad()
def embeddings(caminhos):
    """Gera uma "impressão digital" (vetor de números) para cada foto.

    Fotos parecidas têm vetores parecidos. Usado para achar fotos do mesmo objeto.
    """
    m = models.resnet50(weights=models.ResNet50_Weights.IMAGENET1K_V2)
    m.fc = nn.Identity()  # tira a última camada: queremos o vetor, não a classe
    m.to(DEVICE).eval()
    saida = []
    for k in range(0, len(caminhos), 32):  # 32 fotos por vez
        x = torch.stack([TF_AVAL(Image.open(p).convert("RGB")) for p in caminhos[k:k + 32]]).to(DEVICE)
        saida.append(m(x).cpu())
    return nn.functional.normalize(torch.cat(saida), dim=1).numpy()


def numero(p):
    """Pega o número do nome do arquivo. Ex.: Plastic_250.jpg -> 250."""
    return int(p.stem.rsplit("_", 1)[1])


def agrupar(E, y, caminhos):
    """Dá um número de grupo para cada foto. Mesmo grupo = provavelmente mesmo objeto."""
    # Passo 1: junta fotos parecidas (dentro de cada classe).
    grupos = np.full(len(y), -1)
    deslocamento = 0  # evita que grupos de classes diferentes tenham o mesmo número
    for c in range(len(CLASSES)):
        idx = np.where(y == c)[0]
        g = AgglomerativeClustering(n_clusters=None, distance_threshold=LIMIAR,
                                    metric="cosine", linkage="average").fit_predict(E[idx])
        grupos[idx] = g + deslocamento
        deslocamento += g.max() + 1

    # Passo 2 (union-find): junta grupos de fotos em sequencia na mesma classe
    pai = list(range(grupos.max() + 1))

    def raiz(a):
        # Acha o grupo "chefe" de um grupo.
        while pai[a] != a:
            pai[a] = pai[pai[a]]
            a = pai[a]
        return a

    nums = np.array([numero(p) for p in caminhos])
    for c in range(len(CLASSES)):
        idx = np.where(y == c)[0]
        idx = idx[np.argsort(nums[idx])]  # ordena pelo número do arquivo
        for a, b in zip(idx, idx[1:]):  # compara cada foto com a seguinte
            if nums[b] - nums[a] <= VIZINHANCA and E[a] @ E[b] >= SIM_SEQUENCIA:
                pai[raiz(grupos[a])] = raiz(grupos[b])  # junta os dois grupos
    # Renumera os grupos de 0 em diante.
    return np.unique([raiz(g) for g in grupos], return_inverse=True)[1]


def dividir(y, grupos):
    """Separa treino, validação e teste sem dividir um mesmo objeto entre eles."""
    # 5 folds -> 1 fold (~20%) para teste
    resto, teste = next(StratifiedGroupKFold(5, shuffle=True, random_state=SEED).split(y, y, grupos))
    # ~15% do resto para validacao
    tr, va = next(StratifiedGroupKFold(7, shuffle=True, random_state=SEED).split(resto, y[resto], grupos[resto]))
    return resto[tr], resto[va], teste


class Imagens(Dataset):
    """Entrega as fotos uma a uma para o PyTorch, já transformadas."""

    def __init__(self, caminhos, rotulos, tf):
        self.caminhos, self.rotulos, self.tf = caminhos, rotulos, tf

    def __len__(self):
        return len(self.caminhos)

    def __getitem__(self, i):
        return self.tf(Image.open(self.caminhos[i]).convert("RGB")), int(self.rotulos[i])


def criar_modelo():
    """ResNet50 já treinada na ImageNet, adaptada para 3 plásticos (transfer learning)."""
    m = models.resnet50(weights=models.ResNet50_Weights.IMAGENET1K_V2)
    # Congela tudo: a maior parte do modelo já sabe reconhecer formas e texturas.
    for p in m.parameters():
        p.requires_grad = False
    # Troca a última camada por uma nova que responde 3 classes.
    m.fc = nn.Sequential(nn.Dropout(0.5), nn.Linear(2048, 512), nn.ReLU(), nn.Dropout(0.3), nn.Linear(512, 3))
    # Libera para treinar só o último bloco e a camada nova.
    for p in list(m.layer4.parameters()) + list(m.fc.parameters()):
        p.requires_grad = True
    return m.to(DEVICE)


@torch.no_grad()
def prever(m, loader):
    """Roda o modelo e devolve (respostas certas, respostas do modelo)."""
    m.eval()
    yt, yp = [], []
    for x, y in loader:
        yp.extend(m(x.to(DEVICE)).argmax(1).cpu().numpy().tolist())
        yt.extend(y.numpy().tolist())
    return yt, yp


def main():
    torch.manual_seed(SEED)
    np.random.seed(SEED)

    # 1. Agrupa as fotos por objeto e divide treino / validação / teste.
    caminhos, y = listar_imagens()
    grupos = agrupar(embeddings(caminhos), y, caminhos)
    tr, va, te = dividir(y, grupos)
    # Garante que nenhum objeto do teste aparece no treino ou na validação.
    assert not (set(grupos[tr]) | set(grupos[va])) & set(grupos[te])

    # Salva a divisão em grupos.csv (usada depois pelos modelos clássicos).
    conjunto = np.empty(len(y), dtype=object)
    conjunto[tr], conjunto[va], conjunto[te] = "treino", "validacao", "teste"
    pd.DataFrame({"caminho": [str(p.relative_to(RAIZ)) for p in caminhos], "classe": [CLASSES[i] for i in y],
                  "grupo": grupos, "conjunto": conjunto}).to_csv(RAIZ / "dados_processados" / "grupos.csv", index=False)
    print(f"{len(y)} fotos, {len(set(grupos))} objetos estimados | "
          f"treino {len(tr)}, validacao {len(va)}, teste {len(te)}")

    # 2. Prepara os carregadores de fotos de cada conjunto.
    sel = lambda idx: ([caminhos[i] for i in idx], y[idx])
    ld_tr = DataLoader(Imagens(*sel(tr), TF_TREINO), batch_size=BATCH_SIZE, shuffle=True)
    ld_va = DataLoader(Imagens(*sel(va), TF_AVAL), batch_size=BATCH_SIZE)
    ld_te = DataLoader(Imagens(*sel(te), TF_AVAL), batch_size=BATCH_SIZE)

    # 3. Treina.
    m = criar_modelo()
    crit = nn.CrossEntropyLoss()  # mede o quanto o modelo errou
    # O último bloco aprende mais devagar (LR * 0.1) que a camada nova.
    opt = optim.Adam([{"params": m.layer4.parameters(), "lr": LR * 0.1}, {"params": m.fc.parameters(), "lr": LR}])
    hist = {"train_loss": [], "train_acc": [], "val_acc": [], "val_f1": []}
    melhor = -1

    for ep in range(EPOCHS):
        # Uma volta completa pelas fotos de treino.
        m.train()
        perda, acertos, total = 0.0, 0, 0
        for x, yy in ld_tr:
            x, yy = x.to(DEVICE), yy.to(DEVICE)
            opt.zero_grad()
            out = m(x)  # modelo chuta
            loss = crit(out, yy)  # calcula o erro
            loss.backward()  # descobre como corrigir
            opt.step()  # corrige um pouco
            perda += loss.item()
            acertos += (out.argmax(1) == yy).sum().item()
            total += len(yy)
        # Mede o desempenho na validação.
        yt, yp = prever(m, ld_va)
        va_acc, va_f1 = accuracy_score(yt, yp), f1_score(yt, yp, average="macro")
        hist["train_loss"].append(perda / len(ld_tr))
        hist["train_acc"].append(acertos / total)
        hist["val_acc"].append(va_acc)
        hist["val_f1"].append(va_f1)
        # Guarda o modelo se for o melhor até agora.
        if va_acc > melhor:
            melhor = va_acc
            torch.save(m.state_dict(), MODELOS / "cnn_plastic_grupos.pth")
        print(f"Epoch {ep + 1}: Loss={hist['train_loss'][-1]:.3f}, Train_Acc={hist['train_acc'][-1]:.3f}, "
              f"Val_Acc={va_acc:.3f}, Val_F1={va_f1:.3f}")

    # 4. Teste final com o melhor modelo, em fotos que ele nunca viu.
    m.load_state_dict(torch.load(MODELOS / "cnn_plastic_grupos.pth", map_location=DEVICE))
    yt, yp = prever(m, ld_te)
    print(f"\nTeste - Acuracia: {accuracy_score(yt, yp):.3f}  F1-macro: {f1_score(yt, yp, average='macro'):.3f}")
    print(classification_report(yt, yp, target_names=CLASSES, digits=3))

    # 5. Salva o histórico e as respostas do teste.
    json.dump({"classes": CLASSES, "limiar_grupo": LIMIAR, "vizinhanca": VIZINHANCA, "sim_sequencia": SIM_SEQUENCIA, "n_objetos": int(len(set(grupos))),
               "n": {"treino": len(tr), "validacao": len(va), "teste": len(te)},
               "historico": hist, "melhor_epoca": int(np.argmax(hist["val_acc"]) + 1),
               "teste": {"y_true": yt, "y_pred": yp}},
              open(MODELOS / "cnn_grupos_resultado.json", "w"), indent=2)


if __name__ == "__main__":
    main()
