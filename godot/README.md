# Freelite — primeira base Godot 4

Protótipo 3D independente para começar a explorar Godot. **Não é uma migração completa do Freelite**: não contém mapa, armas, multiplayer, bots, HUD de partida nem os sistemas do jogo Three.js. O jogo principal e os bots não foram alterados.

## O que está implementado
- Cena 3D criada ao iniciar: chão com colisão, luz direcional e céu.
- Personagem original importado de `character_soldier_anim.glb` (arquivo de ~1,37 MB; mantido por hard link com a fonte local para não duplicar espaço em disco).
- Controlador `CharacterBody3D`: caminhar, gravidade e salto; câmera em terceira pessoa.
- Animações originais encontradas no GLB: `idle`, `walk`, `run`, `jump`, `shoot`. Esta base usa idle/walk/run/jump; tiro ainda não está ligado a uma ação.
- Controles de teclado: WASD ou setas; Espaço para pular.
- Controles touch na tela: setas direcionais e PULAR. São botões simples, não um joystick analógico.

## Abrir e testar
1. Abra esta pasta no Godot 4 (recomendado Godot 4.3 ou posterior) e importe o projeto.
2. Execute `scenes/main.tscn` ou pressione F6/F5.
3. No computador, use WASD/setas e Espaço. Para interface móvel, execute no aparelho/emulador com toque; mantenha uma seta pressionada para andar.

## Estado e limitações
A sintaxe foi revisada em texto, e o conteúdo do GLB foi lido: 43 nós e cinco animações listadas acima. **Não foi possível validar/importar/executar no editor Godot neste ambiente porque `godot`/`godot4` não está instalado.** Portanto, escala/orientação do modelo e execução das cenas ainda precisam de validação real no Godot. Este protótipo não substitui nem publica sobre o Freelite principal.
