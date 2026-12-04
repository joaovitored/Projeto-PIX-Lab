"""AUT01/AUT02: jornada no navegador e acessibilidade básica."""
from playwright.sync_api import expect
import pytest
from app.banco import CHAVES, PIN_TESTE


def abrir_revisao(page, url, valor='500,00'):
    page.goto(url)
    expect(page.get_by_test_id('saldo')).to_have_text('R$ 2.000,00')
    page.get_by_label('Chave PIX', exact=True).fill(CHAVES['email'])
    page.get_by_label('Valor (R$)').fill(valor)
    page.get_by_role('button', name='Conferir destinatário').click()
    expect(page.get_by_test_id('destinatario')).to_have_text('Cliente Teste B')


@pytest.mark.parametrize('metodo', ['senha','biometria'])
def test_ct01_pix_valido(ambiente, page, metodo):
    _, url = ambiente()
    abrir_revisao(page, url)
    expect(page.get_by_test_id('valor-revisado')).to_have_text('R$ 500,00')
    page.get_by_label('Conferi os dados do destinatário').check()
    page.get_by_label('Método de autenticação').select_option(metodo)
    if metodo == 'senha':
        page.get_by_label('Senha de teste', exact=True).fill(PIN_TESTE)
    page.get_by_role('button', name='Confirmar PIX').click()
    expect(page.get_by_role('status')).to_contain_text('PIX realizado com sucesso!')
    expect(page.get_by_test_id('saldo')).to_have_text('R$ 1.500,00')
    expect(page.get_by_test_id('quantidade')).to_have_text('1')


def test_ct01_conferencia_e_senha_invalida(ambiente, page):
    _, url = ambiente()
    abrir_revisao(page, url)
    page.get_by_label('Senha de teste', exact=True).fill(PIN_TESTE)
    page.get_by_role('button', name='Confirmar PIX').click()
    expect(page.get_by_role('status')).to_contain_text('Confirme o destinatário')
    page.get_by_label('Conferi os dados do destinatário').check()
    page.get_by_label('Senha de teste', exact=True).fill('000000')
    page.get_by_role('button', name='Confirmar PIX').click()
    expect(page.get_by_role('status')).to_contain_text('Autenticação inválida')
    expect(page.get_by_test_id('saldo')).to_have_text('R$ 2.000,00')


def test_ct02_saldo_insuficiente_interface(ambiente, page):
    _, url = ambiente()
    page.goto(url)
    page.get_by_label('Chave PIX', exact=True).fill(CHAVES['email'])
    page.get_by_label('Valor (R$)').fill('2000,01')
    page.get_by_role('button', name='Conferir destinatário').click()
    expect(page.get_by_role('status')).to_contain_text('Saldo insuficiente')
    expect(page.get_by_test_id('saldo')).to_have_text('R$ 2.000,00')


def test_ct05_repetir_confirmacao_interface(ambiente, page):
    _, url = ambiente()
    abrir_revisao(page, url)
    page.get_by_label('Conferi os dados do destinatário').check()
    page.get_by_label('Senha de teste', exact=True).fill(PIN_TESTE)
    botao = page.get_by_role('button', name='Confirmar PIX')
    botao.click()
    expect(page.get_by_role('status')).to_contain_text('PIX realizado com sucesso')
    botao.click()
    expect(page.get_by_role('status')).to_contain_text('Solicitação duplicada')
    expect(page.get_by_test_id('saldo')).to_have_text('R$ 1.500,00')
    expect(page.get_by_test_id('quantidade')).to_have_text('1')


def test_acessibilidade_basica_teclado(ambiente, page):
    _, url = ambiente()
    page.goto(url)
    expect(page.locator('html')).to_have_attribute('lang','pt-BR')
    expect(page.get_by_role('status')).to_have_attribute('aria-live','polite')
    page.keyboard.press('Tab')
    expect(page.get_by_label('Tipo de chave PIX')).to_be_focused()
    page.keyboard.press('Tab')
    expect(page.get_by_label('Chave PIX', exact=True)).to_be_focused()
    page.keyboard.press('Tab')
    expect(page.get_by_label('Valor (R$)')).to_be_focused()
    page.keyboard.press('Tab')
    expect(page.get_by_role('button', name='Conferir destinatário')).to_be_focused()
