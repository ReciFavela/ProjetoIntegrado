# Integração com o repositório Grupo1

Comparamos este projeto com [ReciFavela/Grupo1](https://github.com/ReciFavela/Grupo1)
(branches `main` e `doccker`) e aproveitamos o que fazia sentido.

| Item do Grupo1 | Decisão | Onde está |
|---|---|---|
| `.env.example` + configuração por variáveis de ambiente | **Adotado** | `.env.example`, `recifavela/config.py` |
| MinIO para guardar imagens originais | **Adotado como opcional** (perfil `com-minio`) | `infra/docker-compose.yml` |
| Credenciais fixas no código/compose (`admin123`, `password123`) | **Rejeitado** — agora vêm do `.env` | `infra/docker-compose.yml` |
| Avaliação separada por pasta de origem (HDPE, LDPE, PS…) | Conceito mantido na avaliação por classe | `docs/ESTUDO_MODELOS.md` |
| Loop de câmera ao vivo (`worker/code.py`) | Já coberto pelo `SOURCE_MODE=camera` do worker | `infra/worker/worker.py` |
| Classificador binário PET × NOT_PET (ResNet18, 99% — dataset sintético) | **Não adotado**: dataset sintético, mede outra coisa, e o relatório pede 3 tipos de plástico. Os pesos (`best_model.pth`) não foram copiados | — |
| `scripts/split_data.py`, `src/train.py` | Não adotados: nosso split por objeto evita vazamento | `scripts/treinar_cnn_grupos.py` |
| `src/organize.py` | Descartado: tem caminho de uma máquina pessoal fixo no código | — |
| `src/api.py`, `src/camera.py` | Vazios no Grupo1, nada a aproveitar | — |

## Se quiser usar o PET × NOT_PET depois

Exporte o `best_model.pth` do Grupo1 para ONNX (ResNet18, 2 classes), salve em outra pasta com um `classes.json`
`{"classes": ["NOT_PET", "PET"]}` e rode com `--modelo <pasta>`. O pipeline de análise aceita qualquer lista de classes.
