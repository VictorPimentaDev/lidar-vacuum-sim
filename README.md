# lidar-vacuum-sim

Um aspirador de brinquedo, uma sala inventada e um LiDAR de 360°. A ideia é ver os raios encontrando as paredes enquanto o robô percorre faixas de limpeza e desvia dos obstáculos.

![Simulação própria de um robô aspirador em uma sala 3D, com raios verdes, retornos LiDAR e área varrida](docs/demo.gif)

[Ver o MP4 em 1080×1080](docs/lidar-3d.mp4). São 24 segundos de vídeo para 180 segundos simulados, em reprodução 7,5×. A animação vem da execução de `sim.py`; cada quadro tem pose e distâncias registradas em [docs/lidar-3d.json](docs/lidar-3d.json).

## Rodar

Python 3.10 ou mais recente. O núcleo e seus testes usam só a biblioteca padrão:

```sh
python3 sim.py --seconds 180
python3 -m unittest -v test_sim
```

Para renderizar, use Pillow e um FFmpeg com encoder `libx264` disponível no PATH. No Mac usado aqui, o FFmpeg já estava instalado.

```sh
python3 -m venv .venv
.venv/bin/python -m pip install -r requirements.txt
.venv/bin/python -m unittest -v
.venv/bin/python render.py --output docs/minha-demo.mp4
```

O renderizador recusa sobrescrever uma saída existente. `--preview --output docs/minha-previa.png` gera o quadro final, com o percurso completo do início ao fim. `--size 720`, `--fps 24` e `--seconds 24` ajustam a exportação.

## O que está acontecendo

O mapa de 8 × 6 m é feito de retângulos definidos aqui. A* conecta faixas alternadas em uma grade de 20 cm, com margem para o corpo do robô. Um controlador cinemático gira e avança até cada ponto. Os retornos frontais limitam a velocidade, e uma checagem do corpo impede entrar nos obstáculos.

O LiDAR calcula a primeira interseção de 120 raios com as paredes e os obstáculos, com alcance de 7 m. A imagem desenha 40 desses raios para ficar legível e acumula todos os retornos em células de 5 cm. A nuvem é **planar**, exibida numa cena 3D com o sensor a 29 cm do chão.

A linha dourada é o caminho real do robô: cada posição registrada em `sim.path` a cada passo de 25 ms, acumulada conforme ele anda, com marcas de início e fim.

O piso verde marca células alcançadas pela escova virtual. O percentual usa todo o piso livre como denominador, inclusive as bordas que o robô não alcança. Não é uma medição de sujeira removida. A demo termina com 861 de 1.090 células varridas, cerca de 79%, sem paradas por colisão.

É um modelo simples: mapa conhecido, pose exata, obstáculos parados, sem ruído, SLAM, rodas com dinâmica ou contato físico. O render usa projeção 3D e ordenação de faces. Não é captura de Gazebo, RViz, Webots nem do simulador acadêmico original.

## Contexto acadêmico e autoria

O contexto é um projeto de robótica do Insper. A fonte indicada e confirmada por Victor é [insper-classroom/projeto-final-enzolagameplays](https://github.com/insper-classroom/projeto-final-enzolagameplays), que permanece privada e intocada.

Esta é uma implementação independente, preparada localmente. O código, a geometria e as imagens desta demo foram criados aqui; o código, os mapas e o template acadêmicos não foram reutilizados. A inspeção da fonte identificou A* e bibliotecas de processamento de mapas e plotagem. Ela não confirmou uma simulação LiDAR executável.

**A publicação está bloqueada.** A fonte não apresentou licença declarada nas evidências consultadas. O histórico contém um indício de coautoria sem identificação confiável da conta e do noreply. Isso não permite atribuir todo o trabalho acadêmico a Victor nem substituir os créditos por suposições. A autoria humana do template e dos mapas também segue pendente.

Não há licença MIT adicionada, remoto novo ou commits nesta preparação. Os créditos humanos e os trailers dos futuros commits dependem de confirmação. Veja [a análise de proveniência](docs/PROVENIENCIA.md) antes de reutilizar ou publicar qualquer material relacionado ao projeto acadêmico.
