# Freelite na Godot

Base inicial da migração do Freelite para Godot 4. O jogo publicado continua na versão original. Esta base ainda não tem o mapa original, partidas, armas completas, bots ou os demais sistemas, portanto não é o jogo completo.

## Inclui
- Personagem original e animações idle, walk, run, jump e shoot.
- Cena 3D de treino com alvos, coberturas, mira e contador de acertos.
- Movimentação relativa à câmera, salto e tiro contra os alvos.
- Teclado (WASD ou setas, espaço para pular e F ou clique esquerdo para atirar) e botões de toque.

## Verificação
Na Godot 4.8, a cena foi executada em modo headless e um teste automatizado confirmou o carregamento do personagem e animações, o movimento para frente e o acerto do alvo central. O teste headless não mostra a tela e não substitui um teste visual, de toque ou de desempenho em um celular.
