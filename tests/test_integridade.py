"""AUT02: idempotência, concorrência, falhas de resposta e checklist de logs."""
import json
from concurrent.futures import ThreadPoolExecutor
from threading import Barrier
from urllib.request import Request, urlopen
from playwright.sync_api import expect
from app.banco import CHAVES, PIN_TESTE
from tests.test_regras import revisar, confirmar
from tests.test_jornada import abrir_revisao


def test_ct05_reenvio_apos_resposta_indisponivel(ambiente, api):
    banco, url = ambiente()
    oid = revisar(api, url).json()['operacao_id']
    banco.falhar_apos_debito = True
    primeira = confirmar(api, url, oid)
    assert primeira.status == 503
    assert banco.estado()['saldo_centavos'] == 150000
    assert confirmar(api, url, oid).json()['codigo'] == 'PIX-003'
    assert banco.estado()['transferencias'] == 1
    assert banco.estado()['saldo_centavos'] == 150000


def test_ct05_queda_de_conexao_no_navegador(ambiente, page):
    banco, url = ambiente()
    abrir_revisao(page, url)
    page.get_by_label('Conferi os dados do destinatário').check()
    page.get_by_label('Senha de teste', exact=True).fill(PIN_TESTE)
    rota = '**/api/confirmar'
    def resposta_perdida(route):
        # Envia ao servidor, mas simula perda da resposta para a interface.
        response = route.fetch()
        assert response.ok
        route.abort('connectionreset')
    page.route(rota, resposta_perdida)
    botao = page.get_by_role('button', name='Confirmar PIX')
    botao.click()
    expect(page.get_by_role('status')).to_contain_text('Conexão indisponível')
    assert banco.estado()['saldo_centavos'] == 150000
    page.unroute(rota, resposta_perdida)
    botao.click()
    expect(page.get_by_role('status')).to_contain_text('Solicitação duplicada')
    expect(page.get_by_test_id('saldo')).to_have_text('R$ 1.500,00')


def test_ct05_confirmacoes_simultaneas(ambiente, api):
    banco, url = ambiente()
    oid = revisar(api, url).json()['operacao_id']
    barreira = Barrier(8, timeout=10)
    dados = json.dumps({'operacao_id':oid,'metodo':'senha','senha':PIN_TESTE,'conferido':True}).encode()
    def enviar(_):
        # Cliente independente: objetos Playwright não são thread-safe.
        barreira.wait()
        req = Request(url+'/api/confirmar', data=dados, headers={'Content-Type':'application/json'})
        with urlopen(req, timeout=10) as resposta:
            return json.load(resposta)['codigo']
    with ThreadPoolExecutor(max_workers=8) as pool:
        codigos = list(pool.map(enviar, range(8)))
    assert codigos.count('PIX-200') == 1
    assert codigos.count('PIX-003') == 7
    assert banco.estado()['saldo_centavos'] == 150000
    assert banco.estado()['transferencias'] == 1


def test_ct05_logs_sem_dados_sensiveis(ambiente, api):
    banco, url = ambiente()
    for tipo, chave in CHAVES.items():
        oid = revisar(api, url, '10', tipo, chave).json()['operacao_id']
        confirmar(api, url, oid, senha='SEGREDO_TESTE', token='TOKEN_FICTICIO')
        confirmar(api, url, oid, token='TOKEN_FICTICIO', biometria='BIO_TESTE')
        confirmar(api, url, oid)
    registros = [json.loads(linha) for linha in banco.arquivo_log.read_text(encoding='utf-8').splitlines()]
    assert registros
    permitidos = {'evento_id','hora_simulada','codigo','status','operacao_id'}
    proibidos = [*CHAVES.values(), PIN_TESTE, 'SEGREDO_TESTE','TOKEN_FICTICIO','BIO_TESTE','Cliente Teste B']
    for registro in registros:
        assert set(registro) <= permitidos
        assert {'evento_id','hora_simulada','codigo','status'} <= set(registro)
        assert all(v not in proibidos for v in registro.values())
        assert all(s not in json.dumps(registro) for s in proibidos if s not in (PIN_TESTE, CHAVES['cpf'], CHAVES['cnpj']))
    assert any(r['codigo']=='PIX-003' for r in registros)
    assert api.get(url+'/api/logs').status == 404
