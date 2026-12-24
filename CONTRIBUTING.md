# Como contribuir

1. Descreva um problema reproduzível com identificadores e datas inventados.
2. Acrescente um teste que reproduza o cenário e confirme que falha antes do ajuste.
3. Faça a menor alteração necessária e execute `python -m unittest discover -s tests -v`.
4. Se mudar o contrato, atualize o README e os exemplos. Inclua o resultado esperado.

Use apenas exemplos criados do zero. Não anexe mensagens originais, imagens de sistemas,
arquivos de configuração, credenciais, exportações de bancos ou dados pessoais, mesmo
em relatos de erro. Uma troca de nome é insuficiente para tornar um caso real fictício.

Antes de compartilhar, confira os arquivos e as diferenças com `git diff --cached`.
Remova caminhos locais, contatos, dados de teste reais e referências a serviços internos.
Mantenha clientes de serviços e integrações autenticadas em projetos separados.
