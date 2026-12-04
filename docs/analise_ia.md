# Exercício de análise de logs com IA

Use exclusivamente o arquivo `logs_ficticios.jsonl` desta pasta. Nenhum serviço de IA é chamado pelo projeto.

Prompt sugerido:

> Atue como analista de Quality Engineering. Examine somente os eventos sintéticos fornecidos. Conte ocorrências por código, agrupe os erros, diferencie rejeições esperadas de possíveis defeitos, sugira hipóteses e casos de teste. Não invente causas. Não solicite dados pessoais, credenciais ou acesso a sistemas. Indique o que precisa de validação humana. Não execute ações financeiras.

Resultado esperado da contagem (referência manual, não saída real de IA): PIX-001 = 2; PIX-002, PIX-003, PIX-004 e PIX-200 = 1 cada. Verificar os resultados esperados antes de registrar um defeito. Uma rejeição pode ser o comportamento correto. Para a duplicidade, conferir o número de débitos, não apenas o código de retorno.

Antes de enviar dados a qualquer IA: usar ambiente autorizado, revisar campos e outputs, não incluir logs reais, segredos, chaves ou biometria. Registrar versão do prompt, evidências e revisão humana. A IA não autoriza transações.
