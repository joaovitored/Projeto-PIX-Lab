# PIX Lab — Quality Engineering com Playwright

Projeto didático em Python para praticar os cinco cenários do plano de testes da dinâmica PIX. Um pequeno aplicativo web e uma API HTTP locais simulam uma transferência. Não há conexão bancária, dinheiro real, DICT, serviços externos ou credenciais reais.

## 1. Instalação (Windows / PowerShell)

Extraia o ZIP e abra a pasta `pix-playwright` no VS Code. Abra o terminal integrado (PowerShell). Requer Python 3.10+ e internet apenas para instalar dependências e o navegador.

```powershell
python -m venv .venv
.\.venv\Scripts\Activate.ps1
python -m pip install -r requirements.txt
python -m playwright install chromium
```

Se a ativação do ambiente virtual for bloqueada pela política da empresa, não é necessário alterá-la. Use diretamente `.\.venv\Scripts\python.exe` no lugar de `python` em todos os comandos após criar o ambiente. Em Linux/macOS, a ativação é `source .venv/bin/activate`.

## 2. Executar o aplicativo manualmente

```powershell
python -m app.servidor
```

Abra http://127.0.0.1:8000 no navegador. Preencha a chave `destinatario@example.com`, valor `500,00`, clique em **Conferir destinatário**, confira Cliente Teste B, marque a caixa, informe a senha de laboratório `123456` e clique em **Confirmar PIX**. O saldo esperado é R$ 1.500,00. Clique novamente na mesma confirmação: o sistema deve sinalizar duplicidade, sem outro débito.

Para testar o limite noturno, encerre o servidor com Ctrl+C e execute:

```powershell
python -m app.servidor --hora 22:00:00
```

Informe `1000,01`: deve ser rejeitado. Use `1000,00`: deve ser permitido se nenhum limite tiver sido consumido. A hora é fixa e fictícia; o período adotado no laboratório é 22h–06h. O limite disponível diminui com as transferências noturnas. Reiniciar o servidor restaura o saldo inicial. Os logs manuais ficam em `logs/manual.jsonl` (acumulados entre execuções).

| Dado | Valor de laboratório |
|---|---|
| Saldo inicial | R$ 2.000,00 |
| Limite noturno inicial | R$ 1.000,00 |
| Senha de confirmação | 123456 |
| E-mail existente | destinatario@example.com |
| E-mail inexistente | inexistente@example.com |
| CPF sintético | 00000000191 |
| CNPJ sintético | 00000000000191 |
| Telefone sintético | +5500000000000 |
| Chave aleatória sintética | 11111111-2222-4333-8444-555555555555 |

Todos os valores são fixtures de laboratório, não dados obtidos de pessoas reais; não os consulte em serviços externos. O formato de telefone e e-mail é simplificado. CPF/CNPJ usam dígitos verificadores numéricos. A existência é consultada apenas no cadastro local. A biometria é um resultado simulado, não leitura de sensor. Não use senha ou chave pessoal.

## 3. Executar testes automatizados

Não precisa deixar o servidor manual aberto. O Pytest inicia uma instância isolada em uma porta livre a cada teste e a encerra ao final. Cada teste começa com saldo e limite restaurados.

```powershell
python -m pytest -v
```

Para acompanhar os testes de interface no Chromium:

```powershell
python -m pytest tests/test_jornada.py -v --headed
```

Para executar somente as regras da API ou a integridade:

```powershell
python -m pytest tests/test_regras.py -v
python -m pytest tests/test_integridade.py -v
```

Para gerar relatório XML (JUnit):

```powershell
python -m pytest -v --junitxml=relatorio.xml
```

Opcional: se já houver Chromium instalado e o binário for compatível com Playwright, configure `PIX_CHROMIUM_PATH` com o caminho do executável. Não é necessário na instalação padrão.

## 4. Estrutura

```text
pix-playwright/
├── app/
│   ├── banco.py          # Regras financeiras, autenticação simulada, logs
│   ├── servidor.py       # API HTTP e servidor local
│   └── index.html        # Interface web
├── tests/
│   ├── conftest.py       # Fixtures: servidor, navegador e cliente API
│   ├── test_regras.py    # AUT01: BVA e EP via API
│   ├── test_jornada.py   # Jornada do usuário e acessibilidade básica
│   └── test_integridade.py # AUT02: duplicidade, rede, concorrência e logs
├── docs/
│   ├── duplicidade.feature # Cenário BDD (documentação)
│   ├── logs_ficticios.jsonl
│   └── analise_ia.md
├── pytest.ini
├── requirements.txt
└── README.md
```

## 5. Rastreabilidade ao plano de testes

| Cenário | O que é testado | Técnica |
|---|---|---|
| CT01 — PIX válido | Destinatário, senha/biometria válida e inválida, confirmação obrigatória, saldo final, revalidação antes do débito | EP / BVA |
| CT02 — Saldo e valores | Negativo, zero, centavo mínimo, saldo exato, um centavo acima, formatos inválidos | BVA / EP |
| CT03 — Limite noturno | R$ 999,99, R$ 1.000,00 e R$ 1.000,01; transições de horário e limite acumulado | BVA |
| CT04 — Chaves | Cinco tipos cadastrados, formato inválido, campo vazio e chave inexistente | EP |
| CT05 — Integridade | Repetição de confirmação, perda de resposta, HTTP 503 após débito, concorrência e logs sem segredos | Error Guessing / Checklist |

As duas propostas de automação do plano são implementadas como grupos de testes: AUT01 (regras e jornada) e AUT02 (integridade e logs). A API usa `playwright.request`; a interface usa `page`, `get_by_label`, `get_by_role` e `expect`. O teste concorrente usa oito clientes HTTP independentes da biblioteca padrão para não compartilhar objetos Playwright entre threads. Pytest parametriza entradas e oráculos esperados. O arquivo Gherkin é documentação BDD, coberta pelo teste `test_ct05_repetir_confirmacao_interface`; não requer plugin BDD.

## 6. Tipos de testes e limites do laboratório

- Funcional: regras de negócio, validação e confirmação.
- Integração: comunicação navegador/API e estado do servidor local.
- Segurança: autenticação simulada, confirmação obrigatória, ausência de campos sensíveis nos logs e ausência de rota pública de logs.
- Regressão: reexecute a suíte inteira após alterações.
- Concorrência: oito solicitações simultâneas devem resultar em apenas um débito. Não é benchmark de desempenho nem teste de carga com SLA.
- Acessibilidade: idioma, rótulos, navegação por teclado e região de status; não certifica WCAG.
- Usabilidade e biometria real: avaliação manual (fora da cobertura automatizada integral).

Checklist manual: conferir clareza das mensagens, destinatário e valor, navegação por teclado, contraste e zoom, foco, visualização em tela móvel e leitura por tecnologia assistiva. Avaliar biometria real apenas em ambiente autorizado com infraestrutura apropriada. Revisar permissões de arquivos de log e políticas de retenção; o projeto não implementa RBAC ou controle de acesso corporativo.

O servidor guarda estado em memória e usa um lock para evitar duplicidade dentro de uma execução. A idempotência vale para o mesmo identificador de operação, não para qualquer PIX de mesmo valor. Um sistema real precisa de persistência transacional, autenticação robusta, isolamento por conta, recuperação de estado entre sessões, gestão de segredos, criptografia, controle de acesso e integração bancária autorizada. Não exponha o simulador na internet nem o utilize em produção. As regras de horários e limites são fictícias, não regras oficiais do PIX.

## 7. Aplicação segura de IA

Veja `docs/analise_ia.md` para um exercício de análise de logs fictícios. A IA é opcional, não é integrada ao aplicativo e nunca recebe dados reais ou autoriza transferências.

## 8. Validação durante a criação

Foram coletados 44 casos de teste parametrizados; 37 passaram, e os sete casos de navegador não puderam ser validados porque a navegação local do Chromium foi bloqueada pelo ambiente de criação (`ERR_BLOCKED_BY_ADMINISTRATOR`). Veja `docs/validacao.md`. Execute a suíte no seu computador para obter os resultados do seu ambiente.
