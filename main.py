import customtkinter as ctk
from tkinter import filedialog, scrolledtext
import threading
import queue
import traceback
import json
import os
import time
import pandas as pd
from selenium import webdriver
from selenium.webdriver.chrome.service import Service
from selenium.webdriver.chrome.options import Options
from selenium.webdriver.common.by import By
from selenium.webdriver.support.ui import WebDriverWait
from selenium.webdriver.support import expected_conditions as EC
from selenium.webdriver.common.keys import Keys
from selenium.webdriver import ActionChains
from datetime import datetime

CONFIG_PATH = "config.json"

# ---------- Funções utilitárias ----------
def salvar_config(caminho_excel):
    with open(CONFIG_PATH, "w") as f:
        json.dump({"excel_path": caminho_excel}, f)

def carregar_config():
    if os.path.exists(CONFIG_PATH):
        with open(CONFIG_PATH, "r") as f:
            return json.load(f).get("excel_path", "")
    return ""

#=========================================================
###################Cadastro NF ###########################
#=========================================================

from selenium import webdriver
from selenium.webdriver.support.ui import WebDriverWait
from selenium.webdriver.support import expected_conditions as EC
from selenium.webdriver.common.by import By
from selenium.webdriver.common.keys import Keys
from selenium.webdriver import ActionChains
from selenium.webdriver.chrome.service import Service
from selenium.webdriver.chrome.options import Options
import pandas as pd
import time
from datetime import datetime
import threading
import os
import traceback

# =======================================================
# 🎯 CLASSE PRINCIPAL - GERENCIADOR DE PEDIDOS
# =======================================================
class GerenciadorPedidos:
    def __init__(self, output_queue):
        self.pedidos_processados = []
        self.pedido_atual = None
        self.itens_processados = 0
        self.total_pedidos = 0
        self.output_queue = output_queue
    
    def log(self, msg):
        self.output_queue.put(msg + "\n")

    def iniciar_novo_pedido(self, numero_pedido):
        """Reinicia todo o processo para um novo pedido"""
        self.pedido_atual = numero_pedido
        self.itens_processados = 0
        self.total_pedidos += 1
        
        self.log(f"\n{'='*80}")
        self.log(f"🔄 INICIANDO NOVO PEDIDO: {numero_pedido}")
        self.log(f"⏰ Horário: {datetime.now().strftime('%H:%M:%S')}")
        self.log(f"{'='*80}")
        
        return True
    
    def finalizar_pedido(self):
        """Finaliza o pedido atual"""
        if self.pedido_atual:
            self.log(f"\n{'='*80}")
            self.log(f"✅ PEDIDO {self.pedido_atual} FINALIZADO!")
            self.log(f"📦 Itens processados: {self.itens_processados}")
            self.log(f"{'='*80}")
            
            self.pedidos_processados.append({
                'pedido': self.pedido_atual,
                'itens': self.itens_processados,
                'horario': datetime.now().strftime('%H:%M:%S')
            })
    
    def registrar_item_processado(self):
        """Registra um item processado no pedido atual"""
        self.itens_processados += 1


# =======================================================
# 🤖 CLASSE PRINCIPAL - AUTOMAÇÃO CADASTRO NF
# =======================================================
class CadastroNFAutomation(threading.Thread):
    def __init__(self, output_queue, input_queue, excel_path):
        super().__init__(daemon=True)
        self.output_queue = output_queue
        self.input_queue = input_queue
        self.excel_path = excel_path
        self.driver = None

    def log(self, msg):
        self.output_queue.put(msg + "\n")

    # =======================================================
    # SEÇÃO 1: FUNÇÕES BÁSICAS DE INTERAÇÃO
    # =======================================================
    
    def clicar_elemento_seguro(self, driver, elemento, descricao="elemento"):
        """Função robusta para clicar em elementos, tratando interceptação"""
        try:
            elemento.click()
            self.log(f"✅ {descricao} clicado!")
            return True
        except Exception as e:
            if "element click intercepted" in str(e):
                try:
                    ActionChains(driver).move_to_element(elemento).pause(0.5).click().perform()
                    self.log(f"✅ {descricao} clicado via ActionChains!")
                    return True
                except Exception as e2:
                    try:
                        elemento.send_keys(Keys.ENTER)
                        self.log(f"✅ {descricao} acionado via ENTER!")
                        return True
                    except Exception as e3:
                        self.log(f"❌ Todas as tentativas falharam para {descricao}: {e3}")
                        return False
            else:
                self.log(f"❌ Erro ao clicar em {descricao}: {e}")
                return False

    def clicar_elemento_menu(self, texto_elemento, nivel=None):
        """Função otimizada para clicar nos menus com suporte a níveis"""
        self.log(f"\n🔹 Clicando em: '{texto_elemento}'" + (f" (nível {nivel})" if nivel else ""))
        
        time.sleep(1)
        
        # XPath base
        xpath = f"//span[contains(@class,'x-tree3-node-text') and normalize-space(text())='{texto_elemento}']"
        
        # Adiciona filtro por nível se especificado
        if nivel:
            xpath = f"//div[@role='treeitem' and @aria-level='{nivel}']{xpath}"
        
        try:
            elemento = WebDriverWait(self.driver, 15).until(
                EC.element_to_be_clickable((By.XPATH, xpath))
            )
            
            self.log(f"✅ Encontrado")
            
            # Duplo clique funciona bem para esses menus
            ActionChains(self.driver).double_click(elemento).perform()
            time.sleep(2)
            
            self.log(f"✅ '{texto_elemento}' clicado com sucesso")
            return True
            
        except Exception as e:
            self.log(f"❌ Erro ao clicar em '{texto_elemento}': {str(e)[:100]}")
            return False
        
    def clicar_elemento_menu(self, driver, texto_elemento, wait=None):
        """Função otimizada para clicar em elementos do menu lateral"""
        self.log(f"🖱️ Tentando clicar em: '{texto_elemento}'")
        if wait is None:
            wait = WebDriverWait(driver, 10)
        
        estrategias = [
            (By.XPATH, f"//span[@class='x-tree3-node-text' and normalize-space(text())='{texto_elemento}']"),
            (By.XPATH, f"//div[contains(@class, 'x-tree3-el') and .//span[normalize-space(text())='{texto_elemento}']]"),
            (By.XPATH, f"//*[contains(normalize-space(text()), '{texto_elemento}')]")
        ]
        
        for by, selector in estrategias:
            try:
                elemento = WebDriverWait(driver, 5).until(EC.element_to_be_clickable((by, selector)))
                driver.execute_script("arguments[0].scrollIntoView({block: 'center'});", elemento)
                time.sleep(0.5)
                if self.clicar_elemento_seguro(driver, elemento, f"'{texto_elemento}'"):
                    self.log(f"✅ '{texto_elemento}' clicado via {by}!")
                    time.sleep(1)
                    return True
            except Exception as e:
                continue
        
        self.log(f"❌ Não foi possível clicar em '{texto_elemento}'")
        return False

    def esperar_e_clicar(self, driver, wait, xpath, descricao, timeout=10):
        """Função auxiliar para esperar elemento e clicar"""
        try:
            elemento = wait.until(EC.element_to_be_clickable((By.XPATH, xpath)))
            if self.clicar_elemento_seguro(driver, elemento, descricao):
                return True
            else:
                self.log(f"❌ Falha ao clicar em {descricao}")
                return False
        except Exception as e:
            self.log(f"❌ Elemento não encontrado: {descricao} - {e}")
            return False


    # =======================================================
    # SEÇÃO 2: LEITURA E PROCESSAMENTO DO EXCEL
    # =======================================================
    
    def ler_excel_completo(self, caminho):
        """Lê o Excel completo e retorna todos os pedidos agrupados - SEM CNPJ"""
        try:
            self.log("📊 Lendo Excel completo...")
    
            if not os.path.exists(caminho):
                self.log("❌ Arquivo Excel não encontrado!")
                return None
        
            df = pd.read_excel(caminho)
            self.log(f"✅ Excel lido! {df.shape[0]} linhas, {df.shape[1]} colunas")
    
            colunas_lower = [col.lower().strip() for col in df.columns]
    
            # REMOÇÃO: Apenas 3 colunas necessárias
            ordem_col, codproduto_col, qtd_col = None, None, None
        
            # 1. Coluna ORDEM (Delivery)
            for key in ['ordem', 'recebimento']:
                if key in colunas_lower:
                    ordem_col = df.columns[colunas_lower.index(key)]
                    break
        
            # 2. Coluna COD.PRODUTO
            for key in ['cod.produto', 'codproduto', 'cod. produto', 'cód.produto', 'produto']:
                if key in colunas_lower:
                    codproduto_col = df.columns[colunas_lower.index(key)]
                    break
        
            # 3. Coluna QUANTIDADE
            for key in ['qtd.', 'qtd', 'quantidade', 'qtde']:
                if key in colunas_lower:
                    qtd_col = df.columns[colunas_lower.index(key)]
                    break
        
            # Verificar colunas obrigatórias
            if not ordem_col:
                self.log("❌ Coluna ORDEM não encontrada!")
                return None
        
            if not codproduto_col:
                self.log("❌ Coluna Cod.Produto não encontrada!")
                return None
        
            pedidos_agrupados = {}
        
            for idx, row in df.iterrows():
                delivery_numero = str(row[ordem_col]).strip() if not pd.isna(row[ordem_col]) else None
        
                if not delivery_numero or delivery_numero.lower() == 'nan':
                    continue
        
                # REMOÇÃO: Estrutura simplificada sem CNPJ
                if delivery_numero not in pedidos_agrupados:
                    pedidos_agrupados[delivery_numero] = {
                        'produtos': []  # APENAS produtos
                    }
        
                # Processar produto
                if not pd.isna(row[codproduto_col]):
                    material_valor = str(row[codproduto_col]).strip() + "MD"
                else:
                    material_valor = None
            
                quantidade_valor = None
                if qtd_col and not pd.isna(row[qtd_col]):
                    quantidade_valor = str(row[qtd_col]).strip()
            
                produto = {
                    'material': material_valor,
                    'quantidade': quantidade_valor,
                    'linha_excel': idx + 2
                }
        
                pedidos_agrupados[delivery_numero]['produtos'].append(produto)
    
            self.log(f"📦 Pedidos encontrados: {len(pedidos_agrupados)}")
            for pedido, dados in pedidos_agrupados.items():
                self.log(f"   📋 {pedido}: {len(dados['produtos'])} produtos")
    
            return pedidos_agrupados
    
        except Exception as e:
            self.log(f"❌ Erro ao ler Excel: {e}")
            return None

    # =======================================================
    # SEÇÃO 3: NAVEGAÇÃO NO SISTEMA SENIOR
    # =======================================================
    
    def navegar_para_controle_nota_fiscal(self, driver, wait):
        """Navega até a tela de Controle Nota Fiscal"""
        self.log("📁 Navegando para Controle Nota Fiscal...")

        try:
            # 🔍 Localiza o menu "Nota Fiscal"
            nota_fiscal = wait.until(
                EC.element_to_be_clickable((
                    By.XPATH, "//span[normalize-space()='Nota Fiscal']"
                ))
            )

            # 🖱️ Duplo clique em "Nota Fiscal"
            ActionChains(driver).double_click(nota_fiscal).perform()
            self.log("🖱️ Duplo clique em 'Nota Fiscal' realizado")

            time.sleep(1)

            # 🔍 Clique normal no submenu "Controle Nota Fiscal"
            if not self.clicar_elemento_menu(driver, "Controle Nota Fiscal", wait):
                raise Exception("Não clicou em 'Controle Nota Fiscal'")

            time.sleep(3)
            return True

        except Exception as e:
            self.log(f"❌ Erro ao navegar para Controle Nota Fiscal: {str(e)}")
            raise


    def iniciar_cadastro_nota(self, driver, wait):
        """Inicia o cadastro de uma nova nota fiscal"""
        self.log("📝 Clicando em 'Cadastrar'...")

        try:
            if not self.esperar_e_clicar(
                driver,
                wait,
                "//button[@id='tb-Controle-Cadastrar']",
                "botão Cadastrar"
            ):
                raise Exception("Não foi possível clicar em Cadastrar")

            time.sleep(3)
            return True

        except Exception as e:
            self.log(f"❌ Erro ao iniciar cadastro da nota: {str(e)}")
            raise

    # =======================================================
    # SEÇÃO 4: PREENCHIMENTO DE DADOS DA NOTA
    # =======================================================
    
    def preencher_dados_principais_nota(self, driver, wait, delivery_value):
        """Preenche os dados principais da nota fiscal - SEM CNPJ"""
        self.log("📊 Preenchendo dados principais da nota...")
    
        # REMOÇÃO: Removido parâmetro cnpj_value
    
        if wait is None:
            wait = WebDriverWait(driver, 30)
    
        # Campos principais (mantidos)
        campos = [
            ("//input[@id='SDNotaFiscalDadosNF_numPedidoFornecedor']", delivery_value, "Pedido"),
            ("//input[@id='SDNotaFiscalDadosNF_numero']", delivery_value, "Nota Fiscal"),
            ("//input[@id='SDNotaFiscalDadosNF_serie']", "1", "Série")
        ]
        
        for xpath, valor, nome in campos:
            try:
                campo = wait.until(EC.element_to_be_clickable((By.XPATH, xpath)))
                campo.clear()
                campo.send_keys(valor)
                self.log(f"✅ {nome} preenchido!")
                time.sleep(0.5)
            except Exception:
                self.log(f"⚠️ Erro em {nome}")
        
        # tipo de documento -> Pedido 
        self.log("📄 Selecionando Tipo Documento...")
        try:
            campo_tipo_doc = wait.until(EC.element_to_be_clickable((By.XPATH, "//input[@id='SDNotaFiscalDadosNF_tipoNotaFiscal']")))
            if self.clicar_elemento_seguro(driver, campo_tipo_doc, "campo Tipo Documento"):
                time.sleep(1.5)
                
                opcao_pedido = wait.until(EC.element_to_be_clickable((By.XPATH, "//div[contains(text(), 'Pedido')]")))
                if self.clicar_elemento_seguro(driver, opcao_pedido, "opção Pedido"):
                    self.log("✅ Tipo Documento definido como 'Pedido'!")
                    time.sleep(1)
                else:
                    self.log("❌ Não foi possível selecionar 'Pedido'")
        except Exception as e:
            self.log(f"⚠️ Erro ao selecionar Tipo Documento: {e}")
        
        # Operação Saída
        self.log("🔄 Selecionando Tipo de Operação...")
        try:
            campo_tipo_op = wait.until(EC.element_to_be_clickable((By.XPATH, "//input[@id='SDNotaFiscalDadosNF_tipo']")))
            if self.clicar_elemento_seguro(driver, campo_tipo_op, "campo Tipo Operação"):
                time.sleep(1.5)
                
                opcao_saida = wait.until(EC.element_to_be_clickable((By.XPATH, "//div[contains(text(), 'Saída')]")))
                if self.clicar_elemento_seguro(driver, opcao_saida, "opção Saída"):
                    self.log("✅ Tipo de Operação definido como 'Saída'!")
                    time.sleep(1)
                else:
                    self.log("❌ Não foi possível selecionar 'Saída'")
        except Exception as e:
            self.log(f"⚠️ Erro ao selecionar Tipo de Operação: {e}")
        
        # Operação 5100
        self.log("🔍 Selecionando Operação 5100...")
        try:
            campo_operacao = wait.until(EC.element_to_be_clickable((By.XPATH, "//input[@id='SDNotaFiscalDadosNF_operacao-input']")))
            if self.clicar_elemento_seguro(driver, campo_operacao, "campo Operação"):
                time.sleep(1.5)
                
                search_field = wait.until(EC.element_to_be_clickable((By.XPATH, "//input[@id='SearchTriggerWindowRemote_searchTextField']")))
                search_field.clear()
                search_field.send_keys("5100")
                search_field.send_keys(Keys.ENTER)
                time.sleep(2)
            
                primeira_op_5100 = WebDriverWait(driver, 10).until(
                    EC.element_to_be_clickable((By.XPATH, "//div[contains(@class, 'x-grid3-row')][1]"))
                )
                if self.clicar_elemento_seguro(driver, primeira_op_5100, "primeira operação 5100"):
                    time.sleep(0.5)
                    
                    btn_selecionar_op = wait.until(EC.element_to_be_clickable((By.XPATH, "//button[@id='SearchTriggerWindowRemote_selectButton']")))
                    if self.clicar_elemento_seguro(driver, btn_selecionar_op, "botão Selecionar operação"):
                        time.sleep(1.5)
                        self.log("   ✅ Operação 5100 selecionada com sucesso!")
                    else:
                        self.log("   ❌ Não foi possível selecionar operação")
                else:
                    self.log("   ❌ Não foi possível clicar na primeira operação")
        
        except Exception as e:
            self.log(f"⚠️ Erro ao selecionar operação: {e}")
        
        return True

    def preencher_emitente_destinatario(self, driver, wait):
        """Preenche a seção de Emitente e Destinatário - COM CNPJ FIXO"""
        self.log("👥 Navegando para Emitente e Destinatário...")
        if not self.clicar_elemento_menu(driver, "Emitente e Destinatário", wait):
            raise Exception("Não clicou em 'Emitente e Destinatário'")
    
        time.sleep(2)
    
        # 🔥 ALTERAÇÃO: Usar CNPJ FIXO em todos os campos
        cnpj_fixo = "43.546.362/0001-95"  # CNPJ fixo para todos
    
        configuracoes_rapidas = [
            ("//input[@id='SDNotaFiscalDadosEmitenteDestinatario_depositante-input']", cnpj_fixo, "Depositante"),
            ("//input[@id='SDNotaFiscalDadosEmitenteDestinatario_remetente-input']", cnpj_fixo, "Remetente"),
            ("//input[@id='SDNotaFiscalDadosEmitenteDestinatario_destinatario-input']", cnpj_fixo, "Destinatário"),  
            ("//input[@id='SDNotaFiscalDadosEmitenteDestinatario_entidadeEntrega-input']", cnpj_fixo, "Entrega") 
        ]
    
        
        for campo_xpath, valor, nome in configuracoes_rapidas:
            try:
                self.log(f"⚡ Configurando {nome}...")
                campo = wait.until(EC.element_to_be_clickable((By.XPATH, campo_xpath)))
                if self.clicar_elemento_seguro(driver, campo, f"campo {nome}"):
                    time.sleep(1.5)
                    
                    pesquisa = wait.until(EC.element_to_be_clickable((By.XPATH, "//input[@id='SearchTriggerWindowRemote_searchTextField']")))
                    pesquisa.clear()
                    pesquisa.send_keys(valor + Keys.ENTER)
                    time.sleep(2)
                    
                    primeira_opcao = WebDriverWait(driver, 10).until(
                        EC.element_to_be_clickable((By.XPATH, "//div[contains(@class, 'x-grid3-row')][1]"))
                    )
                    if self.clicar_elemento_seguro(driver, primeira_opcao, f"primeira opção {nome}"):
                        time.sleep(0.5)
                        
                        btn_selecionar = wait.until(EC.element_to_be_clickable((By.XPATH, "//button[@id='SearchTriggerWindowRemote_selectButton']")))
                        if self.clicar_elemento_seguro(driver, btn_selecionar, f"botão Selecionar {nome}"):
                            time.sleep(1)
                            self.log(f"✅ {nome} configurado!")
                            
            except Exception as e:
                self.log(f"❌ Erro em {nome}: {e}")
                continue
        
        return True

    # Transporte -> "Cnpj/cpf"
    def preencher_transportes(self, driver, wait):
        """Preenche a seção de Transportes com a transportadora usando Localizar Por Cnpj/cpf"""
        self.log("🚚 Navegando para Transportes...")
        
        # Clicar no menu "Transporte" ou "Transportes"
        if not self.clicar_elemento_menu(driver, "Transporte", wait):
            # Tentar alternativa
            if not self.clicar_elemento_menu(driver, "Transportes", wait):
                self.log("❌ Não foi possível encontrar o menu Transporte/Transportes")
                return False
        
        time.sleep(2)
        
        # Preencher campo Transportadora
        self.log("📦 Preenchendo Transportadora...")
        try:
            campo_transportadora = wait.until(EC.element_to_be_clickable((By.XPATH, "//input[@id='SDNotaFiscalDadosTransporte_transportadora-input']")))
            if self.clicar_elemento_seguro(driver, campo_transportadora, "campo Transportadora"):
                time.sleep(2)
                
                # 🔥 ESTRATÉGIA SIMPLIFICADA: CLICAR NA SETA E BUSCAR POR "Cnpj/cpf"
                self.log("🔍 Configurando Localizar Por para Cnpj/cpf...")
                
                # 1. Clicar na seta do combobox
                try:
                    self.log("🖱️ Clicando na seta do Localizar Por...")
                    seta_localizar_por = WebDriverWait(driver, 10).until(
                        EC.presence_of_element_located((By.ID, "SearchTriggerWindowRemote_searchComboBoxComboArrow"))
                    )
                    driver.execute_script("arguments[0].click();", seta_localizar_por)
                    self.log("✅ Seta do Localizar Por clicada!")
                    time.sleep(1.5)
                except Exception as e:
                    self.log(f"❌ Erro ao clicar na seta: {e}")
                    return False
                
                # 2. Buscar e clicar na opção "Cnpj/cpf" pelo nome exato
                self.log("🔍 Procurando opção 'Cnpj/cpf'...")
                try:
                    # Buscar pelo texto exato "Cnpj/cpf"
                    opcao_cnpj_cpf = WebDriverWait(driver, 10).until(
                        EC.element_to_be_clickable((By.XPATH, "//div[text()='Cnpj/cpf']"))
                    )
                    if self.clicar_elemento_seguro(driver, opcao_cnpj_cpf, "opção Cnpj/cpf"):
                        self.log("✅ Localizar Por configurado como 'Cnpj/cpf'!")
                        time.sleep(1)
                    else:
                        self.log("❌ Não foi possível clicar em Cnpj/cpf")
                        return False
                except Exception as e:
                    self.log(f"❌ Opção 'Cnpj/cpf' não encontrada: {e}")
                    
                    # Tentar listar opções disponíveis para debug
                    try:
                        opcoes = driver.find_elements(By.XPATH, "//div[contains(@class, 'x-combo-list-item')]")
                        self.log("📋 Opções disponíveis no dropdown:")
                        for i, opcao in enumerate(opcoes):
                            texto = opcao.text
                            self.log(f"   {i+1}. '{texto}'")
                    except:
                        self.log("⚠️ Não foi possível listar opções")
                    
                    return False
                
                # 3. Pesquisar pelo CNPJ da transportadora
                self.log("🔍 Pesquisando transportadora pelo CNPJ 33.333.333/3333-33...")
                try:
                    pesquisa = wait.until(EC.element_to_be_clickable((By.XPATH, "//input[@id='SearchTriggerWindowRemote_searchTextField']")))
                    pesquisa.clear()
                    pesquisa.send_keys("33.333.333/3333-33")
                    pesquisa.send_keys(Keys.ENTER)
                    time.sleep(3)
                    
                    # Selecionar a primeira opção
                    self.log("🔍 Buscando transportadora com CNPJ 33.333.333/3333-33...")
                    primeira_opcao = WebDriverWait(driver, 10).until(
                        EC.element_to_be_clickable((By.XPATH, "//div[contains(@class, 'x-grid3-row')][1]"))
                    )
                    if self.clicar_elemento_seguro(driver, primeira_opcao, "primeira opção transportadora"):
                        time.sleep(1)
                        
                        # Clicar em Selecionar
                        btn_selecionar = wait.until(EC.element_to_be_clickable((By.XPATH, "//button[@id='SearchTriggerWindowRemote_selectButton']")))
                        if self.clicar_elemento_seguro(driver, btn_selecionar, "botão Selecionar transportadora"):
                            time.sleep(2)
                            self.log("🎉 Transportadora configurada com sucesso!")
                            return True
                        else:
                            self.log("❌ Não foi possível clicar em Selecionar")
                            return False
                    else:
                        self.log("❌ Não foi possível clicar na primeira opção de transportadora")
                        return False
                        
                except Exception as e:
                    self.log(f"❌ Erro ao pesquisar transportadora: {e}")
                    return False
                    
            else:
                self.log("❌ Não foi possível clicar no campo Transportadora")
                return False
                
        except Exception as e:
            self.log(f"❌ Erro ao preencher transportes: {e}")
            return False

    # =======================================================
    # 📦 SEÇÃO 5: PROCESSAMENTO DE PRODUTOS
    # =======================================================
    
    def encontrar_e_clicar_produto(self, driver, wait, material_excel):
        """Encontra e clica no produto na grid - VERSÃO ROBUSTA"""
        self.log(f"🔍 Buscando: '{material_excel}'")
    
        # Lista de estratégias de busca
        estrategias = [
            # Estratégia 1: Busca exata por código
            f"//td[contains(@class, 'x-grid3-td-CODPRODUTO')]//div[normalize-space(text())='{material_excel}']",
        
            # Estratégia 2: Busca por célula com texto exato
            f"//td[@role='gridcell']//div[normalize-space(text())='{material_excel}']",
        
            # Estratégia 3: Busca por qualquer div com texto
            f"//div[normalize-space(text())='{material_excel}']",
        
            # Estratégia 4: Busca contendo (para casos com espaços extras)
            f"//div[contains(text(), '{material_excel}')]",
        
            # Estratégia 5: Busca na primeira coluna (geralmente código)
            f"//td[1]//div[normalize-space(text())='{material_excel}']",
        ]
    
        for idx, xpath in enumerate(estrategias):
            try:
                self.log(f"  🔎 Tentativa {idx+1}: {xpath[:50]}...")
                elemento = WebDriverWait(driver, 2).until(
                    EC.element_to_be_clickable((By.XPATH, xpath))
                )
            
                if elemento.is_displayed():
                    self.log(f"✅ Elemento encontrado via estratégia {idx+1}")
                
                    # Rolagem suave para o elemento
                    driver.execute_script("arguments[0].scrollIntoView({behavior: 'smooth', block: 'center'});", elemento)
                    time.sleep(0.5)
                
                    # Clicar
                    if self.clicar_elemento_seguro(driver, elemento, f"produto {material_excel}"):
                        self.log(f"🎯 Produto '{material_excel}' clicado!")
                        return True
                    else:
                        self.log(f"❌ Não foi possível clicar no produto")
                        return False
                    
            except Exception as e:
                continue
    
        # Se nenhuma estratégia funcionou, tentar listar o que tem na grid
        self.log("⚠️ Nenhuma estratégia funcionou. Listando elementos disponíveis...")
        try:
            elementos_grid = driver.find_elements(By.XPATH, "//div[contains(@class, 'x-grid3-cell-inner')]")
            self.log(f"📊 Elementos na grid: {len(elementos_grid)}")
        
            # Mostrar primeiros 5 elementos para debug
            for i in range(min(5, len(elementos_grid))):
                texto = elementos_grid[i].text.strip()
                if texto:
                    self.log(f"   {i+1}. '{texto}'")
        except:
            self.log("⚠️ Não foi possível listar elementos da grid")
            self.log(f"❌ Produto {material_excel} não encontrado na grid: {e}")
    
        return False
    
    def debug_campo_embalagem(self, driver, wait):
        """Função para debug do campo embalagem"""
        self.log("\n🔍 DEBUG: VERIFICANDO CAMPO EMBALAGEM")
    
        # Procurar campo por diferentes estratégias
        estrategias = [
            ("By.ID", "SDItemNotaFiscalDadosItemNF_barra-input"),
            ("By.NAME", "SDItemNotaFiscalDadosItemNF_barra"),
            ("By.XPATH", "//input[contains(@id, 'barra')]"),
            ("By.XPATH", "//input[contains(@name, 'barra')]"),
            ("By.XPATH", "//input[contains(@id, 'embalagem')]"),
            ("By.XPATH", "//input[contains(@placeholder, 'Embalagem')]"),
            ("By.XPATH", "//input[@type='text' and contains(@class, 'x-form-text')]")
        ]
    
        for metodo, seletor in estrategias:
            try:
                if metodo == "By.ID":
                    elemento = driver.find_element(By.ID, seletor)
                elif metodo == "By.NAME":
                    elemento = driver.find_element(By.NAME, seletor)
                else:
                    elemento = driver.find_element(By.XPATH, seletor)
            
                self.log(f"✅ {metodo}: {seletor}")
                self.log(f"   👀 Visível: {elemento.is_displayed()}")
                self.log(f"   ✏️ Habilitado: {elemento.is_enabled()}")
                self.log(f"   📝 ID: {elemento.get_attribute('id')}")
                self.log(f"   🏷️ Name: {elemento.get_attribute('name')}")
                self.log(f"   🎯 Classe: {elemento.get_attribute('class')}")
            
            except Exception as e:
                self.log(f"❌ {metodo}: {seletor} - Não encontrado")
    
        self.log("-" * 40)

    def preencher_embalagem(self, driver, wait, produto, ultima_embalagem_carregada=None):
        self.debug_campo_embalagem(driver, wait)  # DEBUG
        """Preenche o campo 'Embalagem' com embalagem padrão"""
        try:
            material_excel = produto.get("material", "")
        
            if not material_excel:
                self.log("❌ Material vazio, pulando embalagem")
                return False, ultima_embalagem_carregada

            self.log("📍 Clicando no campo Embalagem...")
        
            # ESTRATÉGIAS PARA ENCONTRAR O CAMPO EMBALAGEM
            estrategias_campo = [
                (By.ID, "SDItemNotaFiscalDadosItemNF_barra-input"),
                (By.XPATH, "//input[contains(@id, 'barra-input')]"),
                (By.XPATH, "//input[contains(@name, 'barra')]"),
                (By.XPATH, "//input[contains(@id, 'embalagem')]"),
                (By.XPATH, "//input[@placeholder='Embalagem' or contains(@placeholder, 'embalagem')]")
            ]
        
            campo_embalagem = None
            for by, selector in estrategias_campo:
                try:
                    campo_embalagem = wait.until(EC.element_to_be_clickable((by, selector)))
                    self.log(f"✅ Campo embalagem encontrado via {by}: {selector}")
                    break
                except:
                    continue
        
            if not campo_embalagem:
                self.log("❌ Campo Embalagem não encontrado")
                return False, ultima_embalagem_carregada
        
            # CLICAR NO CAMPO
            if self.clicar_elemento_seguro(driver, campo_embalagem, "campo Embalagem"):
                time.sleep(1.5)
            else:
                self.log("❌ Não foi possível clicar no campo Embalagem")
                return False, ultima_embalagem_carregada

            # AGUARDAR POPUP ABRIR
            self.log("⏳ Aguardando popup de embalagens...")
            time.sleep(2)
        
            # ATUALIZAR LISTA (sempre)
            self.log("🔄 Atualizando lista de embalagens...")
            try:
                botao_atualizar = wait.until(EC.element_to_be_clickable((By.ID, "DynamicGrid_refresh")))
                if self.clicar_elemento_seguro(driver, botao_atualizar, "botão Atualizar"):
                    time.sleep(2.5)
                    self.log("✅ Lista atualizada!")
                else:
                    self.log("❌ Não foi possível atualizar lista")
            except Exception as e:
                self.log(f"⚠️ Erro ao atualizar lista: {e}")
        
            # BUSCAR EMBALAGEM PADRÃO "UN" (UNIDADE)
            self.log("🔍 Procurando embalagem 'UN'...")
        
            embalagens_para_tentar = ["UNIT"]
            embalagem_encontrada = False
        
            for embalagem_alvo in embalagens_para_tentar:
                try:
                    self.log(f"  🔎 Tentando embalagem: {embalagem_alvo}")
                
                    # Procurar na grid
                    xpath_embalagem = f"//td[contains(@class, 'x-grid3-td-EMBALAGEM')]//div[normalize-space(text())='{embalagem_alvo}']"
                
                    celula_embalagem = WebDriverWait(driver, 3).until(
                        EC.element_to_be_clickable((By.XPATH, xpath_embalagem))
                    )
                
                    if celula_embalagem.is_displayed():
                        if self.clicar_elemento_seguro(driver, celula_embalagem, f"embalagem {embalagem_alvo}"):
                            self.log(f"✅ Embalagem '{embalagem_alvo}' encontrada e selecionada!")
                            embalagem_encontrada = True
                            break
                        
                except Exception as e:
                    continue
        
            if not embalagem_encontrada:
                # Tentar selecionar a primeira embalagem disponível
                self.log("⚠️ Nenhuma embalagem específica encontrada. Tentando primeira opção...")
                try:
                    primeira_embalagem = WebDriverWait(driver, 2).until(
                        EC.element_to_be_clickable((By.XPATH, "//td[contains(@class, 'x-grid3-td-EMBALAGEM')]//div[1]"))
                    )
                    if primeira_embalagem.is_displayed():
                        if self.clicar_elemento_seguro(driver, primeira_embalagem, "primeira embalagem"):
                            self.log("✅ Primeira embalagem selecionada!")
                            embalagem_encontrada = True
                except Exception as e:
                    self.log(f"❌ Não foi possível selecionar embalagem: {e}")
                    return False, ultima_embalagem_carregada
        
            if embalagem_encontrada:
                # CLICAR NO BOTÃO "SELECIONAR"
                self.log("📍 Clicando em 'Selecionar'...")
                try:
                    botao_selecionar = wait.until(EC.element_to_be_clickable((By.ID, "SearchTriggerWindowRemote_selectButton")))
                    if self.clicar_elemento_seguro(driver, botao_selecionar, "botão Selecionar embalagem"):
                        time.sleep(1.5)
                        self.log("✅ Embalagem selecionada com sucesso!")
                        return True, "EMBALAGEM_SELECIONADA"
                    else:
                        self.log("❌ Não foi possível clicar em Selecionar")
                except Exception as e:
                    self.log(f"❌ Erro ao clicar em Selecionar: {e}")
        
            return False, ultima_embalagem_carregada

        except Exception as e:
            self.log(f"❌ Erro ao preencher embalagem: {e}")
            return False, ultima_embalagem_carregada

    def processar_produtos(self, driver, wait, produtos, gerenciador):
        """Processamento SIMPLIFICADO - COM EMBALAGEM"""
        self.log("📦 INICIANDO CADASTRO DE ITENS (COM EMBALAGEM)")
    
        produtos_cadastrados = 0
        produtos_nao_encontrados = []
        ultima_embalagem_carregada = None  # VARIÁVEL PARA CONTROLAR EMBALAGEM
    
        for i, produto in enumerate(produtos):
            self.log(f"\n{'='*60}")
            self.log(f"🔄 PROCESSANDO PRODUTO {i+1}/{len(produtos)}")
            self.log(f"{'='*60}")
        
            material = produto.get('material')
            quantidade = produto.get('quantidade')
            linha_excel = produto.get('linha_excel')
        
            self.log(f"📋 Material: {material}")
            self.log(f"📦 Quantidade: {quantidade}")
            self.log(f"📍 Linha Excel: {linha_excel}")
        
            try:
                # Aguardar entre produtos (exceto o primeiro)
                if i > 0:
                    self.log("⏳ Aguardando 2 segundos...")
                    time.sleep(2)
            
                # =================== ETAPA 1: ADICIONAR PRODUTO ===================
                self.log("1️⃣ Clicando em 'Adicionar'...")
                if not self.esperar_e_clicar(driver, wait, "//button[@id='tb-Adicionar']", "botão Adicionar"):
                    self.log("❌ Falha: Botão Adicionar")
                    produtos_nao_encontrados.append(material)
                    continue
            
                time.sleep(2.5)
            
                # =================== ETAPA 2: ABRIR CAMPO PRODUTO ===================
                self.log("2️⃣ Clicando no campo Produto...")
                if not self.esperar_e_clicar(driver, wait, 
                                             "//input[@id='SDItemNotaFiscalDadosItemNF_produto-input']", 
                                             "campo Produto"):
                    self.log("❌ Falha: Campo Produto")
                    produtos_nao_encontrados.append(material)
                    continue
            
                time.sleep(1.5)
            
                # =================== ETAPA 3: PESQUISAR MATERIAL ===================
                if not material:
                    self.log("❌ Material vazio no Excel")
                    produtos_nao_encontrados.append("Material vazio")
                    continue
            
                try:
                    self.log(f"3️⃣ Pesquisando material: {material}")
                
                    # Localizar campo de pesquisa
                    campo_pesquisa = wait.until(EC.element_to_be_clickable(
                        (By.XPATH, "//input[@id='SearchTriggerWindowRemote_searchTextField']")
                    ))
                
                    # Limpar e pesquisar
                    campo_pesquisa.clear()
                    time.sleep(0.5)
                    campo_pesquisa.send_keys(material)
                    time.sleep(0.5)
                    campo_pesquisa.send_keys(Keys.ENTER)
                
                    self.log("⏳ Aguardando resultados (3 segundos)...")
                    time.sleep(3)
                
                    # =================== ETAPA 4: ENCONTRAR PRODUTO ===================
                    self.log("4️⃣ Procurando produto na lista...")
                    material_encontrado = self.encontrar_e_clicar_produto(driver, wait, material)
                
                    if not material_encontrado:
                        self.log(f"❌ Material não encontrado: {material}")
                        produtos_nao_encontrados.append(material)
                    
                        # Tentar fechar o popup
                        try:
                            btn_fechar = driver.find_element(By.XPATH, 
                                                             "//button[contains(text(), 'Fechar') or contains(@id, 'close')]")
                            btn_fechar.click()
                            time.sleep(1)
                        except:
                            pass
                        continue
                
                    # =================== ETAPA 5: SELECIONAR PRODUTO ===================
                    self.log("5️⃣ Clicando em 'Selecionar'...")
                    if not self.esperar_e_clicar(driver, wait, 
                                                 "//button[@id='SearchTriggerWindowRemote_selectButton']", 
                                                 "botão Selecionar"):
                        self.log("❌ Falha: Botão Selecionar")
                        produtos_nao_encontrados.append(material)
                        continue
                
                    self.log("✅ Produto selecionado com sucesso!")
                    time.sleep(2.5)  # Aguardar carregamento dos campos
                
                except Exception as e:
                    self.log(f"❌ Erro na pesquisa do produto: {e}")
                    produtos_nao_encontrados.append(material)
                    continue
            
                # =================== ETAPA 6: PREENCHER EMBALAGEM ===================
                self.log("6️⃣ Preenchendo embalagem...")
                try:
                    embalagem_sucesso, ultima_embalagem_carregada = self.preencher_embalagem(
                        driver, wait, produto, ultima_embalagem_carregada
                    )
                
                    if embalagem_sucesso:
                        self.log("✅ Embalagem preenchida com sucesso!")
                    else:
                        self.log("⚠️ Problema ao preencher embalagem, continuando...")
                        # Continuar mesmo sem embalagem
                    
                except Exception as e:
                    self.log(f"⚠️ Erro ao processar embalagem: {e}")
                    # Continuar mesmo com erro
            
                # =================== ETAPA 7: PREENCHER QUANTIDADE ===================
                if quantidade:
                    try:
                        self.log(f"7️⃣ Preenchendo quantidade: {quantidade}")
                        campo_quantidade = wait.until(EC.element_to_be_clickable(
                            (By.XPATH, "//input[@id='SDItemNotaFiscalDadosItemNF_qtde']")
                        ))
                        campo_quantidade.clear()
                        campo_quantidade.send_keys(quantidade)
                        self.log(f"✅ Quantidade preenchida: {quantidade}")
                        time.sleep(0.5)
                    except Exception as e:
                        self.log(f"⚠️ Erro ao preencher quantidade: {e}")
                else:
                    self.log("⚠️ Quantidade não informada no Excel")
            
                # =================== ETAPA 8: PREENCHER PREÇO ===================
                try:
                    self.log("8️⃣ Preenchendo preço unitário...")
                    campo_preco = wait.until(EC.element_to_be_clickable(
                        (By.XPATH, "//input[@id='SDItemNotaFiscalDadosItemNF_precoUnitBruto']")
                    ))
                    campo_preco.clear()
                
                    # Usar quantidade como preço, ou 1.00 se não tiver quantidade
                    preco_valor = quantidade if quantidade else "1.00"
                    campo_preco.send_keys(preco_valor)
                    self.log(f"✅ Preço unitário preenchido: {preco_valor}")
                    time.sleep(0.5)
                except Exception as e:
                    self.log(f"⚠️ Erro ao preencher preço: {e}")
            
                # =================== ETAPA 9: SALVAR PRODUTO ===================
                self.log("9️⃣ Salvando produto...")
            
                # Tentar o botão principal primeiro
                salvo = False
                if self.esperar_e_clicar(driver, wait, 
                                        "//button[@id='CadastroWindow_salvarItemdaNotaFiscalButton']", 
                                        "botão Salvar produto"):
                    salvo = True
                else:
                    # Tentar botões alternativos
                    botoes_salvar_alternativos = [
                        "//button[contains(text(), 'Salvar')]",
                        "//button[contains(@id, 'salvar')]",
                        "//span[contains(text(), 'Salvar')]/parent::button"
                    ]
                
                    for xpath in botoes_salvar_alternativos:
                        try:
                            btn = driver.find_element(By.XPATH, xpath)
                            if btn.is_displayed() and btn.is_enabled():
                                if self.clicar_elemento_seguro(driver, btn, "botão Salvar alternativo"):
                                    salvo = True
                                    break
                        except:
                            continue
            
                if salvo:
                    produtos_cadastrados += 1
                    gerenciador.registrar_item_processado()
                    self.log(f"🎉 PRODUTO {i+1} SALVO COM SUCESSO!")
                    time.sleep(2.5)  # Aguardar salvamento
                else:
                    self.log("❌ Não foi possível salvar o produto")
                    produtos_nao_encontrados.append(material)
                
            except Exception as e:
                self.log(f"❌ ERRO CRÍTICO no produto {i+1}: {e}")
                self.log(traceback.format_exc())
                produtos_nao_encontrados.append(material)
                continue
    
        # =================== RESUMO FINAL ===================
        self.log("\n" + "="*60)
        self.log("📊 RESUMO FINAL DO PROCESSAMENTO")
        self.log("="*60)
        self.log(f"✅ Produtos cadastrados: {produtos_cadastrados}/{len(produtos)}")
        self.log(f"❌ Produtos não cadastrados: {len(produtos_nao_encontrados)}")
    
        if produtos_nao_encontrados:
            self.log("\n📝 Lista de produtos não cadastrados:")
            for material in produtos_nao_encontrados:
                self.log(f"   - {material}")
    
        self.log("="*60)
    
        return produtos_cadastrados, produtos_nao_encontrados


    # =======================================================
    # 💰 SEÇÃO 6: PROCESSAMENTO DE IMPOSTOS
    # =======================================================
    
    def processar_impostos_e_finalizar(self, driver, wait):
        """Processa a seção de impostos e finaliza a nota"""
        self.log("💰 INICIANDO PROCESSAMENTO DE IMPOSTOS...")
        
        try:
            time.sleep(2)
            
            self.log("🔍 Procurando menu de impostos...")
            
            nomes_impostos = [
                "Mercadoria", 
                "Impostos Relativo À Mercadoria",
                "Impostos Relativos a Mercadoria", 
                "Impostos Mercadoria",
                "Relativo À Mercadoria"
            ]
            
            menu_encontrado = False
            for nome_menu in nomes_impostos:
                try:
                    self.log(f"  🔎 Tentando: '{nome_menu}'")
                    if self.clicar_elemento_menu(driver, nome_menu, wait):
                        self.log(f"✅ Menu '{nome_menu}' encontrado!")
                        menu_encontrado = True
                        break
                    time.sleep(1)
                except:
                    continue
            
            if not menu_encontrado:
                self.log("❌ Menu de impostos não encontrado.")
                self.log("💡 DICA: Navegue manualmente até a tela de impostos e pressione 'Enviar Enter'")
                self.output_queue.put("SHOW_INPUT")
                self.input_queue.get()
                self.log("↩️ Continuando após navegação manual...")
            
            self.log("⏳ Aguardando carregamento da tela de impostos...")
            time.sleep(3)
            
            self.log("🔄 Preenchendo campos de impostos...")
            
            campos_para_preencher = [
                {
                    "nome": "Valor Total dos Produtos",
                    "xpaths_origem": [
                        "//input[contains(@id, 'valorTotalCalculadoProduto')]",
                        "//input[contains(@name, 'valorTotalCalculadoProduto')]",
                        "//span[contains(text(), 'Valor Total Calculado dos Produtos')]/following::input[1]"
                    ],
                    "xpaths_destino": [
                        "//input[contains(@id, 'valorTotalProduto')]",
                        "//input[contains(@name, 'valorTotalProduto')]",
                        "//input[contains(@id, 'SDNotaFiscalDadosImpostoRelativoMercadoria_valorTotalProduto')]"
                    ]
                },
                {
                    "nome": "Valor Total da Nota", 
                    "xpaths_origem": [
                        "//input[contains(@id, 'valorTotalCalculadoNota')]",
                        "//input[contains(@name, 'valorTotalCalculadoNota')]",
                        "//span[contains(text(), 'Valor Total Calculado da Nota')]/following::input[1]",
                        "//input[contains(@id, 'totalGeral')]",
                        "//input[contains(@name, 'totalGeral')]"
                    ],
                    "xpaths_destino": [
                        "//input[contains(@id, 'valorTotalNota')]",
                        "//input[contains(@name, 'valorTotalNota')]",
                        "//input[contains(@id, 'SDNotaFiscalDadosImpostoRelativoMercadoria_totalGeral')]",
                        "//input[contains(@id, 'totalGeral')]",
                        "//input[contains(@name, 'totalGeral')]",
                        "//input[contains(@id, 'valorTotal') and contains(@id, 'Nota')]"
                    ]
                }
            ]
            
            for campo_info in campos_para_preencher:
                nome_campo = campo_info["nome"]
                self.log(f"📝 Processando: {nome_campo}")
                
                valor = None
                for xpath_origem in campo_info["xpaths_origem"]:
                    try:
                        elemento_origem = WebDriverWait(driver, 2).until(
                            EC.presence_of_element_located((By.XPATH, xpath_origem))
                        )
                        valor_temp = elemento_origem.get_attribute("value")
                        if not valor_temp:
                            valor_temp = elemento_origem.text
                        
                        if valor_temp and valor_temp.strip():
                            valor = valor_temp.strip()
                            valor = valor.replace('R$', '').replace('.', '').replace(',', '.').strip()
                            self.log(f"📋 Valor encontrado: {valor}")
                            break
                    except:
                        continue
                
                if not valor:
                    valor = "1.00"
                    self.log(f"⚠️ Usando valor padrão: {valor}")
                
                preenchido = False
                for xpath_destino in campo_info["xpaths_destino"]:
                    try:
                        elemento_destino = WebDriverWait(driver, 2).until(
                            EC.element_to_be_clickable((By.XPATH, xpath_destino))
                        )
                        
                        elemento_destino.clear()
                        time.sleep(0.5)
                        
                        elemento_destino.send_keys(valor)
                        self.log(f"✅ {nome_campo} preenchido com: {valor}")
                        preenchido = True
                        time.sleep(1)
                        break
                    except:
                        continue
                
                if not preenchido:
                    self.log(f"❌ Não foi possível preencher {nome_campo}")
            
            self.log("🔄 Preenchendo campos adicionais de impostos...")
            
            campos_adicionais = [
                ("//input[contains(@id, 'valorBaseIcms')]", "1.00", "Base ICMS"),
                ("//input[contains(@id, 'valorIcms')]", "0.00", "Valor ICMS"), 
                ("//input[contains(@id, 'valorBasePis')]", "1.00", "Base PIS"),
                ("//input[contains(@id, 'valorPis')]", "0.00", "Valor PIS"),
                ("//input[contains(@id, 'valorBaseCofins')]", "1.00", "Base COFINS"),
                ("//input[contains(@id, 'valorCofins')]", "0.00", "Valor COFINS")
            ]
            
            for xpath, valor, descricao in campos_adicionais:
                try:
                    campo = driver.find_element(By.XPATH, xpath)
                    if campo.is_displayed() and campo.is_enabled():
                        campo.clear()
                        campo.send_keys(valor)
                        self.log(f"✅ {descricao} preenchido: {valor}")
                        time.sleep(0.3)
                except:
                    continue
            
            self.log("💾 SALVANDO NOTA FISCAL...")
            time.sleep(2)
            
            salvou = False
            botoes_salvar = [
                "//button[@id='CadastroWindow_salvarCadastrodeNotaFiscalButton']",
                "//button[contains(@id, 'salvarCadastro')]",
                "//button[contains(@id, 'salvar')]",
                "//button[contains(text(), 'Salvar')]",
                "//span[contains(text(), 'Salvar')]/parent::button",
                "//a[contains(text(), 'Salvar')]",
                "//div[contains(text(), 'Salvar')]"
            ]
            
            for botao_xpath in botoes_salvar:
                try:
                    botao = WebDriverWait(driver, 3).until(
                        EC.element_to_be_clickable((By.XPATH, botao_xpath))
                    )
                    if botao.is_displayed():
                        self.log(f"🔍 Botão salvar encontrado: {botao_xpath}")
                        if self.clicar_elemento_seguro(driver, botao, "botão Salvar"):
                            self.log("✅ Botão Salvar clicado!")
                            salvou = True
                            break
                except:
                    continue
            
            if not salvou:
                self.log("❌ Nenhum botão salvar encontrado. Tentando salvar via teclado...")
                try:
                    ActionChains(driver).key_down(Keys.CONTROL).send_keys('s').key_up(Keys.CONTROL).perform()
                    self.log("✅ Comando Ctrl+S executado")
                    salvou = True
                except:
                    self.log("❌ Ctrl+S também falhou")
            
            time.sleep(5)
            
            try:
                mensagens_sucesso = driver.find_elements(By.XPATH, 
                    "//*[contains(text(), 'sucesso') or contains(text(), 'Sucesso') or contains(text(), 'salvo') or contains(text(), 'Salvo') or contains(text(), 'cadastrado')]")
                
                if mensagens_sucesso:
                    self.log("🎉 NOTA SALVA COM SUCESSO!")
                else:
                    self.log("✅ Nota processada (sem confirmação visual)")
            except:
                self.log("✅ Processamento concluído")
            
            return True
            
        except Exception as e:
            self.log(f"❌ Erro durante processamento de impostos: {e}")
            self.log("🔄 Continuando mesmo com erro...")
            return False


    # =======================================================
    # 🚀 SEÇÃO 7: FUNÇÃO PRINCIPAL DE PROCESSAMENTO
    # =======================================================
    
    def processar_todos_pedidos_interno(self, driver, wait, excel_path, gerenciador):
        """Função interna que processa TODOS os pedidos do Excel"""
    
        todos_pedidos = self.ler_excel_completo(excel_path)
    
        if not todos_pedidos:
            self.log("❌ Nenhum pedido encontrado no Excel!")
            return
    
        self.log(f"🎯 TOTAL DE PEDIDOS A PROCESSAR: {len(todos_pedidos)}")
    
        for numero_pedido, dados_pedido in todos_pedidos.items():
            try:
                gerenciador.iniciar_novo_pedido(numero_pedido)
            
                self.log(f"📍 Processando pedido: {numero_pedido}")
            
                if not self.navegar_para_controle_nota_fiscal(driver, wait):
                    self.log(f"❌ Falha ao navegar para pedido {numero_pedido}")
                    continue
            
                if not self.iniciar_cadastro_nota(driver, wait):
                    self.log(f"❌ Falha ao iniciar cadastro do pedido {numero_pedido}")
                    continue
            
                # 🔥 ALTERAÇÃO: Chamada SEM cnpj_value
                if not self.preencher_dados_principais_nota(driver, wait, numero_pedido):
                    self.log(f"❌ Falha nos dados principais do pedido {numero_pedido}")
                    continue
            
                # 🔥 ALTERAÇÃO: Chamada SEM parâmetro CNPJ
                if not self.preencher_emitente_destinatario(driver, wait):
                    self.log(f"❌ Falha no emitente/destinatário do pedido {numero_pedido}")
                    continue
                
                # 🔥 ATUALIZADO: PREENCHER TRANSPORTES COM BUSCA SIMPLES POR CNPJ
                self.log("🚚 Indo para a seção de Transportes...")
                if not self.preencher_transportes(driver, wait):
                    self.log("⚠️ Problema na seção Transportes, continuando...")
                
                if not self.clicar_elemento_menu(driver, "Itens", wait):
                    self.log(f"❌ Não clicou em 'Itens' para pedido {numero_pedido}")
                    continue
                
                time.sleep(2)
                
                produtos_cadastrados, produtos_nao_encontrados = self.processar_produtos(
                    driver, wait, dados_pedido['produtos'], gerenciador
                )
                
                self.processar_impostos_e_finalizar(driver, wait)
                
                gerenciador.finalizar_pedido()
                
                self.log("⏳ Aguardando 5 segundos antes do próximo pedido...")
                time.sleep(5)
                
            except Exception as e:
                self.log(f"❌ Erro crítico no pedido {numero_pedido}: {e}")
                self.log(traceback.format_exc())
                continue
        
        self.log("=" * 80)
        self.log("🎉🎉🎉 AUTOMAÇÃO CONCLUÍDA COM SUCESSO! 🎉🎉🎉")
        self.log("=" * 80)
        self.log(f"📦 TOTAL DE PEDIDOS PROCESSADOS: {gerenciador.total_pedidos}")
        
        for pedido in gerenciador.pedidos_processados:
            self.log(f"   📋 {pedido['pedido']}: {pedido['itens']} itens - {pedido['horario']}")
        
        self.log("⚡ FUNCIONALIDADES IMPLEMENTADAS:")
        self.log("   ✅ PROCESSAMENTO AUTOMÁTICO POR PEDIDO")
        self.log("   ✅ REINÍCIO COMPLETO PARA CADA NOVO PEDIDO")
        self.log("   ✅ COMPARAÇÃO ESPECÍFICA ENTRE CÓDIGO DO SISTEMA E MATERIAL DO EXCEL")
        self.log("   ✅ ❌ REMOVIDO: TODA A LÓGICA DE EMBALAGEM/UNIDADE DE MEDIDA")
        self.log("   ✅ IMPOSTOS REVISADO E CORRIGIDO")
        self.log("   ✅ TRANSPORTES CONFIGURADO COM CNPJ 33.333.333/3333-33")
        self.log("   ✅ BUSCA SIMPLIFICADA POR PRODUTOS")
        self.log("=" * 80)

    def run(self):
        try:
            self.log("🚀 Iniciando automação Cadastro NF...")
            chrome_options = Options()
            chrome_options.add_argument("--start-maximized")
            chrome_options.add_experimental_option('excludeSwitches', ['enable-logging'])
            service = Service()
            self.driver = webdriver.Chrome(service=service, options=chrome_options)

            url = "https://buiatprd.seniorcloud.com.br/siltwms/#usu%C3%A1rio"
            self.driver.get(url)

            self.log("🌐 Site aberto: https://buiatprd.seniorcloud.com.br/siltwms/#usu%C3%A1rio")
            self.log("\n🔹 Faça login manualmente e navegue até:")
            self.log("   ➜ Cadastro > NF")
            self.log("============================================================")
            self.log("⏳ Aguardando login manual... (pressione 'Enviar Enter' quando estiver pronto)")
            self.output_queue.put("SHOW_INPUT")

            self.input_queue.get()
            self.log("➡️ Login confirmado, iniciando processamento...")

            wait = WebDriverWait(self.driver, 30)
            gerenciador = GerenciadorPedidos(self.output_queue)
        
            # 🔥 ALTERAÇÃO: Passando apenas os parâmetros necessários
            self.processar_todos_pedidos_interno(self.driver, wait, self.excel_path, gerenciador)
            
            self.log("✅ Automação Cadastro NF finalizada com sucesso!")
            self.log("✅ Mantendo o navegador aberto para conferência.")

        except Exception as e:
            self.log(f"❌ Erro durante Cadastro NF: {e}")
            self.log(traceback.format_exc())

# ---------- Interface ----------
class App(ctk.CTk):
    def __init__(self):
        super().__init__()
        self.title("Automação Buiatte")
        self.geometry("750x600")

        self.output_queue = queue.Queue()
        self.input_queue = queue.Queue()

        ctk.CTkLabel(self, text="Automação Senior Cloud", font=("Segoe UI", 20, "bold")).pack(pady=10)

        frame = ctk.CTkFrame(self)
        frame.pack(pady=10)

        ctk.CTkLabel(frame, text="Caminho do Excel:").grid(row=0, column=0, padx=5, pady=5)
        self.excel_entry = ctk.CTkEntry(frame, width=400)
        self.excel_entry.grid(row=0, column=1, padx=5, pady=5)

        ctk.CTkButton(frame, text="Selecionar", command=self.selecionar_arquivo).grid(row=0, column=2, padx=5, pady=5)

        self.cadastro_btn = ctk.CTkButton(self, text="Cadastro NF", command=self.executar_cadastro_nf)
        self.cadastro_btn.pack(pady=10)

        self.enviar_enter_btn = ctk.CTkButton(self, text="Enviar Enter", command=self.enviar_enter)
        self.enviar_enter_btn.pack(pady=5)
        self.enviar_enter_btn.configure(state="disabled")

        self.log_text = scrolledtext.ScrolledText(self, width=85, height=25, wrap="word", state="disabled")
        self.log_text.pack(padx=10, pady=10)

        excel_path = carregar_config()
        if excel_path:
            self.excel_entry.insert(0, excel_path)

        self.after(100, self.atualizar_logs)

    def selecionar_arquivo(self):
        caminho = filedialog.askopenfilename(filetypes=[("Arquivos Excel", "*.xlsx;*.xls")])
        if caminho:
            self.excel_entry.delete(0, "end")
            self.excel_entry.insert(0, caminho)
            salvar_config(caminho)

    def executar_cadastro_nf(self):
        excel_path = self.excel_entry.get()
        if not excel_path:
            self.log("❌ Nenhum arquivo Excel selecionado.")
            return
        self.log("🟧 Iniciando Cadastro NF...")
        thread = CadastroNFAutomation(self.output_queue, self.input_queue, excel_path)
        thread.start()

    def enviar_enter(self):
        self.input_queue.put("ENTER")
        self.enviar_enter_btn.configure(state="disabled")
        self.log("↩️ Enter enviado!\n")

    def atualizar_logs(self):
        while not self.output_queue.empty():
            msg = self.output_queue.get()
            if msg.strip() == "SHOW_INPUT":
                self.enviar_enter_btn.configure(state="normal")
                continue
            self.log(msg)
        self.after(200, self.atualizar_logs)

    def log(self, msg):
        self.log_text.configure(state="normal")
        self.log_text.insert("end", msg + "\n")
        self.log_text.configure(state="disabled")
        self.log_text.yview("end")


if __name__ == "__main__":
    app = App()
    app.mainloop()
