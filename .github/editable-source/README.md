# Fontes editáveis do Freelite

O arquivo ZIP do projeto está guardado nesta pasta em partes Base64 de até 6.000 caracteres. Para reconstruir, ordene `freelite-editable-source.zip.b64.part-NNN` por número, concatene os textos, decodifique Base64 e extraia o ZIP. `MANIFEST.json` registra SHA-256 e conteúdo.

Inclui `src/`, `tests/`, scripts de build e configurações do projeto. Exclui `server/`, `node_modules/` e arquivos de segredos. Os recursos binários externos do projeto não estão neste pacote de fontes.
