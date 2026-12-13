# Melhorias do Freelite original

Os patches foram gerados contra os arquivos de Freelite_projeto_editavel.zip do main no commit 6fd7335b036e781c9d53effd9f6cdf6f6ae7688b. Foram verificados: aplicar cada patch à base reconstrói exatamente os três arquivos locais. A pasta tests contém os testes adicionais; glider-flight-melhorado foi renomeado para preservar o teste original.

As alterações incluem voo e pouso do planador, visual e sombras, e cor do Monte Cinza. A dificuldade dos bots não foi alterada. Na fonte local, 146 testes passaram e o typecheck e build concluíram; não foi verificado em celular real.

ATENÇÃO: este ramo guarda patches e testes, mas não atualiza o jogo publicado. O site atual inclui overlays de Natal e música que não estão no build editável. Não substitua o artefato Pages antes de reconciliar e verificar esses recursos e o workflow.