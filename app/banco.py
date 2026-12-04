"""Banco de laboratório: dinheiro em centavos, relógio fixo e dados sintéticos."""
from datetime import time
from decimal import Decimal
from pathlib import Path
import json
import re
import threading
import uuid

PIN_TESTE = '123456'
CHAVES = {
    'email': 'destinatario@example.com',
    'cpf': '00000000191',
    'cnpj': '00000000000191',
    'telefone': '+5500000000000',
    'aleatoria': '11111111-2222-4333-8444-555555555555',
}


def documento_valido(digitos, pesos):
    if len(set(digitos)) == 1:
        return False
    base = digitos[:-2]
    for pesos_digito in pesos:
        resto = sum(int(n) * p for n, p in zip(base, pesos_digito)) % 11
        base += str(0 if resto < 2 else 11 - resto)
    return base == digitos


def chave_valida(tipo, chave):
    if tipo == 'cpf':
        return bool(re.fullmatch(r'[0-9]{11}', chave)) and documento_valido(chave, [range(10, 1, -1), range(11, 1, -1)])
    if tipo == 'cnpj':
        return bool(re.fullmatch(r'[0-9]{14}', chave)) and documento_valido(chave, [[5,4,3,2,9,8,7,6,5,4,3,2], [6,5,4,3,2,9,8,7,6,5,4,3,2]])
    padroes = {'email': r'[^\s@]+@[^\s@]+\.[^\s@]+', 'telefone': r'\+[1-9][0-9]{7,14}', 'aleatoria': r'[0-9a-fA-F]{8}(?:-[0-9a-fA-F]{4}){3}-[0-9a-fA-F]{12}'}
    return tipo in padroes and bool(re.fullmatch(padroes[tipo], chave))


def moeda(centavos):
    inteiro = f'{centavos // 100:,}'.replace(',', '.')
    return f'R$ {inteiro},{centavos % 100:02d}'


class Banco:
    def __init__(self, hora='15:00:00', arquivo_log=None):
        self.hora = time.fromisoformat(hora)
        self.saldo = 200_000
        self.limite_noturno = 100_000
        self.usado_noturno = 0
        self.operacoes = {}
        self.logs = []
        self.lock = threading.RLock()
        self.arquivo_log = Path(arquivo_log) if arquivo_log else None
        self.falhar_apos_debito = False  # injeção de falha apenas pelo teste Python

    @property
    def noite(self):
        # Horário fictício; término às 06h escolhido para a simulação.
        return self.hora >= time(22) or self.hora < time(6)

    def estado(self):
        with self.lock:
            return {'saldo_centavos': self.saldo, 'saldo': moeda(self.saldo),
                    'hora': self.hora.isoformat(), 'noturno': self.noite,
                    'limite_disponivel_centavos': self.limite_noturno - self.usado_noturno,
                    'limite_disponivel': moeda(self.limite_noturno - self.usado_noturno),
                    'transferencias': sum(o['concluida'] for o in self.operacoes.values())}

    def log(self, codigo, status, operacao=None):
        # Lista permitida de campos: nunca registrar corpo HTTP, chave ou credencial.
        registro = {'evento_id': str(uuid.uuid4()), 'hora_simulada': self.hora.isoformat(),
                    'codigo': codigo, 'status': status}
        if operacao:
            registro['operacao_id'] = operacao
        self.logs.append(registro)
        if self.arquivo_log:
            self.arquivo_log.parent.mkdir(parents=True, exist_ok=True)
            with self.arquivo_log.open('a', encoding='utf-8') as f:
                f.write(json.dumps(registro, ensure_ascii=False) + '\n')

    def erro(self, codigo, mensagem, status=422, operacao=None):
        self.log(codigo, 'REJEITADO', operacao)
        return status, {'codigo': codigo, 'mensagem': mensagem}

    def regra_financeira(self, centavos, operacao=None):
        if centavos <= 0:
            return self.erro('PIX-005', 'Informe um valor maior que zero.', operacao=operacao)
        if centavos > self.saldo:
            return self.erro('PIX-001', 'Saldo insuficiente.', operacao=operacao)
        if self.noite and centavos > self.limite_noturno - self.usado_noturno:
            return self.erro('PIX-002', 'Limite noturno excedido.', operacao=operacao)
        return None

    def revisar(self, dados):
        with self.lock:
            tipo, chave, valor = (dados.get(c, '') for c in ('tipo', 'chave', 'valor'))
            if not all(isinstance(c, str) for c in (tipo, chave, valor)):
                return self.erro('PIX-005', 'Entrada inválida.')
            if not chave_valida(tipo, chave):
                return self.erro('PIX-006', 'Formato de chave inválido.')
            if CHAVES.get(tipo) != chave:
                return self.erro('PIX-004', 'Chave inexistente.')
            if not re.fullmatch(r'-?[0-9]{1,9}(?:[.,][0-9]{1,2})?', valor):
                return self.erro('PIX-005', 'Valor inválido. Use até duas casas decimais.')
            centavos = int(Decimal(valor.replace(',', '.')) * 100)
            erro = self.regra_financeira(centavos)
            if erro:
                return erro
            oid = str(uuid.uuid4())
            self.operacoes[oid] = {'centavos': centavos, 'concluida': False}
            self.log('PIX-100', 'REVISADO', oid)
            return 200, {'operacao_id': oid, 'destinatario': 'Cliente Teste B',
                         'valor': moeda(centavos), 'mensagem': 'Confira o destinatário.'}

    def confirmar(self, dados):
        with self.lock:
            oid = dados.get('operacao_id')
            if not isinstance(oid, str) or oid not in self.operacoes:
                return self.erro('PIX-008', 'Operação não encontrada.', 404)
            if dados.get('conferido') is not True:
                return self.erro('PIX-009', 'Confirme o destinatário.', operacao=oid)
            senha_ok = dados.get('metodo') == 'senha' and dados.get('senha') == PIN_TESTE
            bio_ok = dados.get('metodo') == 'biometria' and dados.get('biometria') == 'simulada_valida'
            if not (senha_ok or bio_ok):
                return self.erro('PIX-007', 'Autenticação inválida.', 401, oid)
            op = self.operacoes[oid]
            if op['concluida']:
                self.log('PIX-003', 'DUPLICADA', oid)
                return 200, {'codigo': 'PIX-003', 'mensagem': 'Solicitação duplicada: PIX já realizado.', 'operacao_id': oid}
            erro = self.regra_financeira(op['centavos'], oid)
            if erro:
                return erro
            self.saldo -= op['centavos']
            if self.noite:
                self.usado_noturno += op['centavos']
            op['concluida'] = True
            self.log('PIX-200', 'SUCESSO', oid)
            if self.falhar_apos_debito:
                self.falhar_apos_debito = False
                self.log('PIX-503', 'RESPOSTA_INDISPONIVEL', oid)
                return 503, {'codigo': 'PIX-503', 'mensagem': 'Resposta indisponível. Reenvie a mesma operação.'}
            return 200, {'codigo': 'PIX-200', 'mensagem': 'PIX realizado com sucesso!', 'operacao_id': oid}
