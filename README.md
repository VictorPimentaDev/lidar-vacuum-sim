# lidar-vacuum-sim

![Python 3.10+](https://img.shields.io/badge/Python-3.10%2B-3776AB?logo=python&logoColor=white)
![Zero Deps Core](https://img.shields.io/badge/Core-Stdlib%20Only-2ea44f)
![Tests](https://img.shields.io/badge/unittest-8%2F8%20passing-brightgreen)

Simulação 3D de um **robô aspirador autônomo com LiDAR planar de 360°**, planejamento de trajetória via **A*** em grade inflada e renderização quadro a quadro do percurso real. O núcleo da simulação e os testes rodam apenas com a biblioteca padrão do Python.

---

## Demonstração visual

![Simulação de um robô aspirador em uma sala 3D com raios verdes, retornos LiDAR e área varrida](docs/demo.gif)

| Quadro final com percurso completo | Vídeo em alta resolução |
| :---: | :---: |
| ![Quadro final da simulação LiDAR 3D](docs/poster.png) | [Assistir MP4 em 1080×1080](docs/lidar-3d.mp4) (24 s para 180 s simulados, 7,5×) |

Cada quadro tem pose e distâncias registradas em [`docs/lidar-3d.json`](docs/lidar-3d.json) a partir da execução real de `sim.py`.

---

## Arquitetura da simulação

```mermaid
flowchart LR
    A[Mapa 8x6 m<br/>paredes e obstáculos] --> B[Grade 20 cm<br/>com margem do robô]
    B --> C[Planejador A*<br/>faixas alternadas]
    C --> D[Controlador cinemático<br/>passo de 25 ms]
    D --> E[LiDAR planar 360°<br/>120 raios · alcance 7 m]
    E --> F[Mapa de cobertura<br/>células de 5 cm]
    D --> G[Trajetória real<br/>sim.path]
    F & G --> H[Renderizador 3D<br/>Pillow + FFmpeg / JSON]
```

### Como funciona
- **Mapa e planejamento:** sala de `8 × 6 m` com obstáculos retangulares. O algoritmo **A*** conecta faixas alternadas de varredura sobre uma grade de `20 cm` inflada com margem de segurança para o corpo do robô.
- **Controle e segurança:** o controlador cinemático gira e avança até cada waypoint; retornos frontais limitam a velocidade e a verificação de footprint impede penetrar obstáculos.
- **LiDAR 360°:** calcula a primeira interseção de **120 raios** (alcance de `7 m`, sensor a `29 cm` do chão). O render desenha 40 raios para legibilidade e acumula todos os retornos em células de `5 cm`.
- **Trajetória e cobertura:** a linha dourada registra todas as posições reais de `sim.path` a cada `25 ms`. O piso verde marca células alcançadas pela escova virtual (**861 de 1.090 células livres**, cerca de **79%**, sem paradas por colisão).

> **Escopo do modelo:** mapa conhecido, pose exata, obstáculos estáticos e projeção 3D própria com ordenação de faces (não usa Gazebo, RViz ou Webots).

---

## Saída real no terminal

Execução de `python3 sim.py --seconds 180`:

```json
{
  "simulated_seconds": 180.0,
  "distance_m": 69.372,
  "cleaned_cells": 861,
  "floor_cells": 1090,
  "coverage_percent": 78.99,
  "route_complete": true,
  "collision_stops": 0,
  "pose": [
    7.45562,
    5.29981,
    0.00437
  ]
}
```

Execução da suíte de testes `python3 -m unittest -v test_sim`:

```text
test_astar_routes_around_wall_and_rejects_unreachable ... ok
test_full_mission_is_collision_free_and_cleans_floor ... ok
test_grid_has_inflation_margin ... ok
test_lidar_first_hit_and_parallel_miss ... ok
test_path_records_every_move ... ok
test_repeatability_and_duration_validation ... ok
test_robot_footprint ... ok
test_scan_endpoints_and_range ... ok
----------------------------------------------------------------------
Ran 8 tests in 0.173s — OK
```

---

## O que foi aprendido

- **Planejamento de caminhos com A*** em grades discretizadas com inflação de obstáculos (configuration space) para evitar colisões do raio do robô.
- **Raycasting planar 360°** para simular leituras de sensor LiDAR, interseção raio-segmento e acúmulo de nuvem de pontos em grade de ocupação.
- **Controle cinemático discreto** com limitação de velocidade orientada por obstáculos frontais e rastreamento de waypoints.
- **Renderização 3D por software** (projeção perspectiva, ordenação de faces e exportação via Pillow + FFmpeg) separada da lógica de simulação.
- **Testes determinísticos** de robótica garantindo repetibilidade, ausência de colisões e invariantes geométricos sem depender de bibliotecas externas.

---

## Estrutura do projeto

```text
lidar-vacuum-sim/
├── sim.py               # Núcleo da simulação (mapa, A*, cinemática e LiDAR 360°)
├── render.py            # Renderizador 3D em PNG/MP4/GIF via Pillow e FFmpeg
├── test_sim.py          # Testes unitários do simulador (stdlib)
├── test_render.py       # Testes do pipeline de renderização
├── requirements.txt     # Dependências opcionais para renderização (Pillow)
└── docs/
    ├── demo.gif         # Animação da simulação completa
    ├── poster.png       # Quadro final com trajetória completa
    ├── lidar-3d.mp4     # Vídeo 1080×1080 da execução
    ├── lidar-3d.json    # Telemetria quadro a quadro
    └── PROVENIENCIA.md  # Contexto acadêmico e proveniência do código
```

---

## Como rodar e testar

### Simulação e testes (somente biblioteca padrão, Python 3.10+)

```sh
python3 sim.py --seconds 180
python3 -m unittest -v test_sim
```

### Renderização de vídeo ou imagem (requer Pillow + FFmpeg com `libx264`)

```sh
python3 -m venv .venv
.venv/bin/python -m pip install -r requirements.txt
.venv/bin/python -m unittest -v
.venv/bin/python render.py --preview --output docs/minha-previa.png
.venv/bin/python render.py --output docs/minha-demo.mp4
```

---

## Contexto acadêmico e autoria

Projeto inspirado na disciplina de robótica do **Insper**. Esta é uma implementação independente desenvolvida localmente; detalhes completos de autoria e proveniência estão em [`docs/PROVENIENCIA.md`](docs/PROVENIENCIA.md).
