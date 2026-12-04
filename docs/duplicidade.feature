# language: pt
Funcionalidade: Transferência bancária via PIX
  Cenário: Impedir a duplicidade de uma transferência PIX
    Dado que um cliente fictício possui saldo disponível de R$ 2.000,00
    E informou uma chave PIX válida e existente
    E selecionou o valor de R$ 500,00
    E conferiu o destinatário e realizou uma autenticação válida
    Quando enviar duas vezes a confirmação da mesma transferência
    Então o sistema deverá efetivar apenas uma transferência PIX
    E deverá realizar apenas um débito de R$ 500,00
    E o saldo final deverá ser de R$ 1.500,00
    E a segunda solicitação deverá ser identificada como duplicada
