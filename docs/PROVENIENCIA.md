# Proveniência e limites

Verificação em 06/11/2026. Fonte confirmada por Victor: [insper-classroom/projeto-final-enzolagameplays](https://github.com/insper-classroom/projeto-final-enzolagameplays). O conector autorizado informou visibilidade privada, branch `main`, permissão de leitura e ausência de permissão de escrita. Não houve clone nem escrita na fonte.

O HEAD consultado foi `6db91abd5d537bd386dd24d5201145780c6ba295`. A API informou `license: null`, sem repositório de template associado nos metadados. A raiz não tinha arquivo de licença. O README descreve um template de robótica, sem declaração de licença ou autoria humana. A flag `is_template: false` da API não resolve a proveniência desse conteúdo.

## Histórico por arquivo

| Material da fonte | Evidência observada | Limite da conclusão |
| --- | --- | --- |
| `astar.py` | Entrou com 209 linhas no commit inicial `2f6ca91a`, registrado pelo Classroom. Recebeu quatro alterações registradas na conta de Victor. | A conta do commit não prova autoria intelectual exclusiva. Restam 110 linhas cuja última alteração registrada é o commit inicial. |
| `map1.pgm` a `map5.pgm` | Adicionados no commit inicial `2f6ca91a`, sem alterações nos commits posteriores examinados. | Autor humano e permissão de redistribuição não identificados. |
| `map6.pgm` a `map8.pgm` | Adicionados em `6db91abd`, cuja mensagem menciona coautoria. | Quem enviou o arquivo não é necessariamente quem criou o mapa. Não há licença confirmada. |
| `resultado_astar.png` | Adicionado em `6d543813`, alterado em `6b4236eb` e `6db91abd`. | O histórico não separa autoria da imagem, código usado e mapas de entrada. |
| `README.md` | Criado pelo Classroom em `2f6ca91a`, recebeu alteração de prazo em `569f46a3`. | O bot não identifica quem escreveu o template. |
| `.gitignore` e `requirements.txt` | Vieram no commit inicial `2f6ca91a`. | Nenhum desses arquivos foi copiado para esta implementação. |

## Trechos de `astar.py`

As faixas completas de linhas, SHAs dos blobs, mudanças por commit e datas estão em [provenance.json](provenance.json). Elas foram calculadas a partir dos cabeçalhos e operações dos diffs, sem exportar o código da fonte. São faixas de última alteração textual, não uma declaração de autoria.

| Commit | Registro do commit | Linhas sobreviventes no HEAD |
| --- | --- | ---: |
| `2f6ca91a` | Classroom, commit inicial | 110 |
| `6d543813` | Conta de Victor | 112 |
| `6b4236eb` | Conta de Victor | 56 |
| `60087bb0` | Conta de Victor | 21 |
| `6db91abd` | Conta de Victor, mensagem `co authored enzola gameplay` | 4 |

São 303 linhas no arquivo, mais a quebra de linha final. As linhas 295 a 298 são as quatro alterações sobreviventes do último commit. A mensagem é indício de coautoria, mas não fornece login nem noreply confiáveis. Nenhum trailer foi inventado.

A inspeção estática encontrou bibliotecas de cálculo, processamento de mapas e plotagem. Não encontrou menções a LiDAR, laser, ray casting, Gazebo, Webots, RViz ou PyBullet. Isso limita a evidência disponível; não comprova o funcionamento de um aspirador no trabalho acadêmico.

## Estado da preparação

O bloqueio de identidade e de direitos permanece. Não foram repetidas consultas a colaboradores, following ou ao perfil cuja consulta foi interrompida. Não houve tentativa de contornar a resposta 404 anterior. O outro projeto, de VANT, não foi usado para inferir participação nesta fonte.

O novo `sim.py`, o renderizador, os testes, os textos e a cena geométrica foram escritos para esta preparação. A* e a interseção geométrica foram implementados de forma independente, sem transplantar trechos, mapas, assets ou exercícios. Não se reivindica autoria exclusiva de Victor sobre o material acadêmico.

Pillow é uma dependência instalada, não incorporada ao código; FFmpeg é um programa externo já disponível no Mac. As fontes tipográficas vêm do sistema, sem arquivos de fonte distribuídos. Não foi concedida licença nova ao material acadêmico nem adicionada licença MIT a esta preparação.

Para uma futura publicação, ainda são necessários: identificação confiável do coautor, confirmação do noreply, créditos aprovados, esclarecimento da autoria e das permissões do template e mapas quando houver reutilização, e revisão dos créditos dos commits principais. Nesta execução, a criação de remoto e a publicação continuam proibidas, mesmo que surja informação nova.
