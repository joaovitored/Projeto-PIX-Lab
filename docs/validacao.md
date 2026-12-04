# Validação realizada durante a criação

- Suíte completa: 44 casos coletados (contando as parametrizações).
- 37 aprovados.
- 7 testes de navegador interrompidos por `net::ERR_BLOCKED_BY_ADMINISTRATOR` ao abrir a URL local. O ambiente de execução bloqueou a navegação do Chromium antes de qualquer interação. Esses testes não foram validados; devem ser reexecutados localmente.
- Reexecução isolada dos testes sem navegador: 37 aprovados, 1 excluído pelo filtro (teste de queda de conexão via navegador).
- Os resultados se referem exclusivamente ao simulador. Não constituem validação de um sistema bancário real.

Comando para verificar todos os testes no computador do usuário: `python -m pytest -v`. Para relatório: `python -m pytest --junitxml=relatorio.xml`.
