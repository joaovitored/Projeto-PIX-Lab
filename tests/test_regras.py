"""AUT01: regras de negócio via API Playwright (BVA e EP)."""
import pytest
from app.banco import CHAVES, PIN_TESTE


def revisar(api, url, valor='500,00', tipo='email', chave=CHAVES['email']):
    return api.post(url + '/api/revisar', data={'tipo': tipo, 'chave': chave, 'valor': valor})


def confirmar(api, url, oid, **alteracoes):
    dados = {'operacao_id': oid, 'metodo': 'senha', 'senha': PIN_TESTE, 'conferido': True}
    dados.update(alteracoes)
    return api.post(url + '/api/confirmar', data=dados)


@pytest.mark.parametrize('valor,centavos,codigo', [
    ('-0,01', None, 'PIX-005'), ('0,00', None, 'PIX-005'),
    ('0,01', 1, None), ('1999,99', 199999, None), ('2000,00', 200000, None),
    ('2000,01', None, 'PIX-001'), ('2500,00', None, 'PIX-001'),
    ('1,001', None, 'PIX-005'), ('abc', None, 'PIX-005'),
])
def test_ct02_fronteiras_saldo(ambiente, api, valor, centavos, codigo):
    banco, url = ambiente()
    resposta = revisar(api, url, valor)
    if codigo:
        assert resposta.status == 422
        assert resposta.json()['codigo'] == codigo
        assert banco.estado()['saldo_centavos'] == 200000
        assert banco.estado()['transferencias'] == 0
    else:
        assert resposta.ok
        assert confirmar(api, url, resposta.json()['operacao_id']).json()['codigo'] == 'PIX-200'
        assert banco.estado()['saldo_centavos'] == 200000 - centavos


@pytest.mark.parametrize('hora,valor,centavos,codigo', [
    ('22:30:00','999,99',99999,None), ('22:30:00','1000,00',100000,None),
    ('22:30:00','1000,01',None,'PIX-002'), ('21:59:59','1000,01',100001,None),
    ('22:00:00','1000,01',None,'PIX-002'), ('22:00:01','1000,01',None,'PIX-002'),
    ('05:59:59','1000,01',None,'PIX-002'), ('06:00:00','1000,01',100001,None),
])
def test_ct03_limite_noturno(ambiente, api, hora, valor, centavos, codigo):
    banco, url = ambiente(hora)
    resposta = revisar(api, url, valor)
    if codigo:
        assert resposta.status == 422 and resposta.json()['codigo'] == codigo
        assert banco.estado()['saldo_centavos'] == 200000
    else:
        assert resposta.ok
        assert confirmar(api, url, resposta.json()['operacao_id']).json()['codigo'] == 'PIX-200'
        assert banco.estado()['saldo_centavos'] == 200000 - centavos


def test_ct03_limite_noturno_acumulado(ambiente, api):
    banco, url = ambiente('23:00:00')
    oid = revisar(api, url, '600').json()['operacao_id']
    assert confirmar(api, url, oid).json()['codigo'] == 'PIX-200'
    assert revisar(api, url, '400,01').json()['codigo'] == 'PIX-002'
    assert banco.estado()['limite_disponivel_centavos'] == 40000


@pytest.mark.parametrize('tipo,chave,codigo', [
    *((tipo, chave, None) for tipo, chave in CHAVES.items()),
    ('email','inexistente@example.com','PIX-004'), ('email','sem-arroba','PIX-006'),
    ('email','','PIX-006'), ('cpf','00000000192','PIX-006'),
    ('cnpj','abc!','PIX-006'), ('telefone','123','PIX-006'),
    ('aleatoria','chave-invalida','PIX-006'),
])
def test_ct04_chaves(ambiente, api, tipo, chave, codigo):
    banco, url = ambiente()
    r = revisar(api, url, tipo=tipo, chave=chave)
    if codigo:
        assert r.status == 422 and r.json()['codigo'] == codigo
    else:
        assert r.ok and r.json()['destinatario'] == 'Cliente Teste B'
    assert banco.estado()['saldo_centavos'] == 200000


def test_ct01_revalidar_saldo_na_confirmacao(ambiente, api):
    banco, url = ambiente()
    a = revisar(api, url, '1500').json()['operacao_id']
    b = revisar(api, url, '1500').json()['operacao_id']
    assert confirmar(api, url, a).json()['codigo'] == 'PIX-200'
    assert confirmar(api, url, b).json()['codigo'] == 'PIX-001'
    assert banco.estado()['saldo_centavos'] == 50000


@pytest.mark.parametrize('alteracoes,codigo', [({'conferido':False},'PIX-009'),({'senha':'000000'},'PIX-007'),({'metodo':'biometria','biometria':'simulada_invalida'},'PIX-007')])
def test_ct01_autenticacao_no_servidor(ambiente, api, alteracoes, codigo):
    banco, url = ambiente()
    oid = revisar(api, url).json()['operacao_id']
    assert confirmar(api, url, oid, **alteracoes).json()['codigo'] == codigo
    assert banco.estado()['transferencias'] == 0
