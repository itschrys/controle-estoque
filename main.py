import sys
from datetime import datetime

from PySide6.QtCore import Qt
from PySide6.QtGui import QIcon, QFont, QPalette, QColor
from PySide6.QtWidgets import (
    QApplication,
    QDialog,
    QFormLayout,
    QHBoxLayout,
    QLineEdit,
    QMainWindow,
    QMessageBox,
    QPushButton,
    QSpinBox,
    QTableWidget,
    QTableWidgetItem,
    QTextEdit,
    QVBoxLayout,
    QWidget,
    QHeaderView,
    QCompleter,
    QAbstractItemView,
    QLabel,
    QFrame,
)

from database import Database


class PecaDialog(QDialog):
    def __init__(self, parent=None, dados=None):
        super().__init__(parent)

        self.db = parent.db if parent is not None else None
        self.modo_edicao = dados is None

        self.setWindowTitle("Cadastrar Peça" if dados is None else "Detalhes da Peça")
        self.resize(520, 480)
        self.setStyleSheet("""
            QDialog {
                background-color: #1e1e2e;
            }
            QLabel {
                color: #cdd6f4;
                font-weight: bold;
                font-size: 11px;
            }
            QLineEdit, QSpinBox, QTextEdit {
                padding: 8px;
                border: 2px solid #45475a;
                border-radius: 6px;
                background-color: #313244;
                color: #cdd6f4;
                font-size: 11px;
            }
            QLineEdit:focus, QSpinBox:focus, QTextEdit:focus {
                border: 2px solid #89b4fa;
            }
            QLineEdit:read-only, QSpinBox:disabled, QTextEdit:read-only {
                background-color: #181825;
                border: 2px solid #313244;
                color: #6c7086;
            }
            QPushButton {
                padding: 10px 20px;
                border-radius: 6px;
                font-weight: bold;
                font-size: 11px;
                border: none;
            }
            QPushButton#btn_salvar {
                background-color: #a6e3a1;
                color: #1e1e2e;
            }
            QPushButton#btn_salvar:hover {
                background-color: #94e2d5;
            }
            QPushButton#btn_editar {
                background-color: #89b4fa;
                color: #1e1e2e;
            }
            QPushButton#btn_editar:hover {
                background-color: #74c7ec;
            }
            QPushButton#btn_cancelar {
                background-color: #585b70;
                color: #cdd6f4;
            }
            QPushButton#btn_cancelar:hover {
                background-color: #6c7086;
            }
            QPushButton:disabled {
                background-color: #313244;
                color: #6c7086;
            }
        """)

        layout = QVBoxLayout()
        layout.setSpacing(15)
        layout.setContentsMargins(20, 20, 20, 20)

        # Título
        titulo = QLabel("📦 " + ("Nova Peça" if dados is None else "Informações da Peça"))
        titulo.setStyleSheet("""
            font-size: 18px;
            font-weight: bold;
            color: #cdd6f4;
            padding: 10px;
        """)
        layout.addWidget(titulo)

        # Separador
        line = QFrame()
        line.setFrameShape(QFrame.HLine)
        line.setFrameShadow(QFrame.Sunken)
        layout.addWidget(line)

        form = QFormLayout()
        form.setSpacing(12)
        form.setLabelAlignment(Qt.AlignRight)

        self.nome = QLineEdit()
        self.marca = QLineEdit()
        self.modelo = QLineEdit()
        self.ano = QSpinBox()
        self.ano.setRange(1900, 2100)
        self.quantidade = QSpinBox()
        self.quantidade.setRange(0, 1_000_000)
        self.local = QLineEdit()
        self.comprou = QLineEdit()
        self.vendeu = QLineEdit()
        self.obs = QTextEdit()
        self.obs.setMaximumHeight(80)

        self._config_autocomplete()

        form.addRow("Nome da Peça *:", self.nome)
        form.addRow("Marca:", self.marca)
        form.addRow("Modelo:", self.modelo)
        form.addRow("Ano:", self.ano)
        form.addRow("Quantidade *:", self.quantidade)
        form.addRow("Local:", self.local)
        form.addRow("Quem comprou:", self.comprou)
        form.addRow("Quem vendeu:", self.vendeu)
        form.addRow("Observações:", self.obs)

        layout.addLayout(form)

        # Botões
        btns = QHBoxLayout()
        btns.setSpacing(10)
        
        self.btn_editar = QPushButton("✏️ Editar")
        self.btn_editar.setObjectName("btn_editar")
        self.btn_salvar = QPushButton("💾 Salvar")
        self.btn_salvar.setObjectName("btn_salvar")
        cancelar = QPushButton("❌ " + ("Fechar" if dados else "Cancelar"))
        cancelar.setObjectName("btn_cancelar")

        self.btn_salvar.clicked.connect(self.on_salvar)
        self.btn_editar.clicked.connect(self.ativar_edicao)
        cancelar.clicked.connect(self.reject)

        if dados is None:
            self.btn_editar.setVisible(False)

        btns.addStretch()
        btns.addWidget(self.btn_editar)
        btns.addWidget(self.btn_salvar)
        btns.addWidget(cancelar)

        layout.addLayout(btns)
        self.setLayout(layout)

        if dados:
            self.carregar(dados)
            self.definir_modo_edicao(False)
        else:
            self.definir_modo_edicao(True)

    def definir_modo_edicao(self, ativo: bool):
        self.modo_edicao = ativo
        self.nome.setReadOnly(not ativo)
        self.marca.setReadOnly(not ativo)
        self.modelo.setReadOnly(not ativo)
        self.local.setReadOnly(not ativo)
        self.comprou.setReadOnly(not ativo)
        self.vendeu.setReadOnly(not ativo)
        self.obs.setReadOnly(not ativo)
        self.ano.setEnabled(ativo)
        self.quantidade.setEnabled(ativo)

        if ativo:
            self.btn_editar.setEnabled(False)
            self.btn_salvar.setEnabled(True)
        else:
            self.btn_editar.setEnabled(True)
            self.btn_salvar.setEnabled(True)

    def ativar_edicao(self):
        self.definir_modo_edicao(True)

    def _config_autocomplete(self):
        if not self.db:
            return

        try:
            nomes = self.db.get_distinct_values("nome") or []
            marcas = self.db.get_distinct_values("marca") or []
            modelos = self.db.get_distinct_values("modelo") or []
            locais = self.db.get_distinct_values("local") or []
            comprou_list = self.db.get_distinct_values("quem_comprou") or []
            vendeu_list = self.db.get_distinct_values("quem_vendeu") or []
        except Exception:
            return

        self._set_completer(self.nome, nomes)
        self._set_completer(self.marca, marcas)
        self._set_completer(self.modelo, modelos)
        self._set_completer(self.local, locais)
        self._set_completer(self.comprou, comprou_list)
        self._set_completer(self.vendeu, vendeu_list)

    def _set_completer(self, line_edit, items):
        if not items:
            return
        completer = QCompleter(items)
        completer.setCaseSensitivity(Qt.CaseInsensitive)
        completer.setFilterMode(Qt.MatchContains)
        line_edit.setCompleter(completer)

    def on_salvar(self):
        if not self.modo_edicao:
            QMessageBox.information(
                self,
                "Somente leitura",
                "Clique em 'Editar' para alterar os dados."
            )
            return

        nome = self.nome.text().strip()
        quantidade = self.quantidade.value()

        if not nome:
            QMessageBox.warning(self, "Campo obrigatório", "O campo 'Nome' é obrigatório.")
            return

        if quantidade <= 0:
            QMessageBox.warning(
                self,
                "Campo obrigatório",
                "A 'Quantidade' deve ser maior que zero."
            )
            return

        self.accept()

    def carregar(self, row):
        cols = row.keys()

        def safe(col, default=""):
            return row[col] if col in cols and row[col] is not None else default

        self.nome.setText(safe("nome"))
        self.marca.setText(safe("marca"))
        self.modelo.setText(safe("modelo"))
        self.ano.setValue(safe("ano", 2000) or 2000)
        self.quantidade.setValue(safe("quantidade", 0) or 0)
        self.local.setText(safe("local"))
        self.comprou.setText(safe("quem_comprou"))
        self.vendeu.setText(safe("quem_vendeu"))
        self.obs.setPlainText(safe("observacoes"))

    def dados(self):
        return {
            "nome": self.nome.text(),
            "marca": self.marca.text(),
            "modelo": self.modelo.text(),
            "ano": self.ano.value(),
            "quantidade": self.quantidade.value(),
            "local": self.local.text(),
            "quem_comprou": self.comprou.text(),
            "quem_vendeu": self.vendeu.text(),
            "observacoes": self.obs.toPlainText(),
            "data_entrada": datetime.now().isoformat(),
        }


class MainWindow(QMainWindow):
    def __init__(self):
        super().__init__()
        self.setWindowTitle("🔧 Sistema de Estoque - Oficina Mecânica")
        self.resize(1200, 700)
        
        self.setStyleSheet("""
            QMainWindow {
                background-color: #11111b;
            }
            QLabel#titulo {
                font-size: 24px;
                font-weight: bold;
                color: #cdd6f4;
                padding: 15px;
            }
            QLabel#contador {
                font-size: 13px;
                color: #bac2de;
                padding: 5px;
            }
            QLineEdit {
                padding: 10px;
                border: 2px solid #45475a;
                border-radius: 6px;
                font-size: 12px;
                background-color: #313244;
                color: #cdd6f4;
            }
            QLineEdit:focus {
                border: 2px solid #89b4fa;
            }
            QPushButton {
                padding: 10px 20px;
                border-radius: 6px;
                font-weight: bold;
                font-size: 11px;
                border: none;
                min-width: 100px;
            }
            QPushButton#btn_buscar {
                background-color: #89b4fa;
                color: #1e1e2e;
            }
            QPushButton#btn_buscar:hover {
                background-color: #74c7ec;
            }
            QPushButton#btn_add {
                background-color: #a6e3a1;
                color: #1e1e2e;
            }
            QPushButton#btn_add:hover {
                background-color: #94e2d5;
            }
            QPushButton#btn_edit {
                background-color: #f9e2af;
                color: #1e1e2e;
            }
            QPushButton#btn_edit:hover {
                background-color: #fab387;
            }
            QPushButton#btn_delete {
                background-color: #f38ba8;
                color: #1e1e2e;
            }
            QPushButton#btn_delete:hover {
                background-color: #eba0ac;
            }
            QPushButton#btn_entrada {
                background-color: #94e2d5;
                color: #1e1e2e;
            }
            QPushButton#btn_entrada:hover {
                background-color: #89dceb;
            }
            QPushButton#btn_saida {
                background-color: #fab387;
                color: #1e1e2e;
            }
            QPushButton#btn_saida:hover {
                background-color: #f9e2af;
            }
            QTableWidget {
                background-color: #1e1e2e;
                border: 2px solid #45475a;
                border-radius: 8px;
                gridline-color: #313244;
                color: #cdd6f4;
            }
            QTableWidget::item {
                padding: 8px;
            }
            QTableWidget::item:selected {
                background-color: #45475a;
                color: #89b4fa;
            }
            QHeaderView::section {
                background-color: #181825;
                color: #cdd6f4;
                padding: 10px;
                border: none;
                font-weight: bold;
                font-size: 11px;
            }
        """)

        self.db = Database()

        # Container principal
        container = QWidget()
        layout = QVBoxLayout()
        layout.setSpacing(15)
        layout.setContentsMargins(20, 20, 20, 20)

        # Cabeçalho
        header = QHBoxLayout()
        titulo = QLabel("🔧 Sistema de Estoque")
        titulo.setObjectName("titulo")
        header.addWidget(titulo)
        
        self.contador = QLabel()
        self.contador.setObjectName("contador")
        self.contador.setAlignment(Qt.AlignRight | Qt.AlignVCenter)
        header.addWidget(self.contador)
        
        layout.addLayout(header)

        # Barra de busca
        search_layout = QHBoxLayout()
        search_layout.setSpacing(10)
        
        self.search = QLineEdit()
        self.search.setPlaceholderText("🔍 Buscar por nome, marca, modelo ou local...")
        self.search.returnPressed.connect(self.carregar_dados)
        
        btn_buscar = QPushButton("🔍 Buscar")
        btn_buscar.setObjectName("btn_buscar")
        btn_buscar.clicked.connect(self.carregar_dados)
        
        search_layout.addWidget(self.search, 4)
        search_layout.addWidget(btn_buscar, 1)

        layout.addLayout(search_layout)

        # Tabela
        self.table = QTableWidget()
        self.table.setColumnCount(11)
        self.table.setHorizontalHeaderLabels(
            [
                "ID",
                "Nome",
                "Marca",
                "Modelo",
                "Ano",
                "Qtd",
                "Local",
                "Comprou",
                "Vendeu",
                "Obs",
                "Entrada/Saída",
            ]
        )

        header = self.table.horizontalHeader()
        header.setSectionResizeMode(QHeaderView.Interactive)
        header.setStretchLastSection(True)
        
        # Define larguras ideais para cada coluna
        self.table.setColumnWidth(0, 60)   # ID
        self.table.setColumnWidth(1, 200)  # Nome
        self.table.setColumnWidth(2, 120)  # Marca
        self.table.setColumnWidth(3, 120)  # Modelo
        self.table.setColumnWidth(4, 80)   # Ano
        self.table.setColumnWidth(5, 80)   # Qtd
        self.table.setColumnWidth(6, 120)  # Local
        self.table.setColumnWidth(7, 120)  # Comprou
        self.table.setColumnWidth(8, 120)  # Vendeu
        self.table.setColumnWidth(9, 150)  # Obs

        self.table.setEditTriggers(QAbstractItemView.NoEditTriggers)
        self.table.setSelectionBehavior(QAbstractItemView.SelectRows)
        self.table.setSelectionMode(QAbstractItemView.SingleSelection)
        self.table.setAlternatingRowColors(True)
        self.table.verticalHeader().setVisible(False)
        
        self.table.doubleClicked.connect(lambda _: self.edit())

        layout.addWidget(self.table)

        # Botões inferiores
        btns = QHBoxLayout()
        btns.setSpacing(10)
        
        add = QPushButton("➕ Adicionar")
        add.setObjectName("btn_add")
        edit_btn = QPushButton("✏️ Editar")
        edit_btn.setObjectName("btn_edit")
        delete = QPushButton("🗑️ Excluir")
        delete.setObjectName("btn_delete")
        entrada = QPushButton("📥 Entrada (+)")
        entrada.setObjectName("btn_entrada")
        saida = QPushButton("📤 Saída (-)")
        saida.setObjectName("btn_saida")

        add.clicked.connect(self.add)
        edit_btn.clicked.connect(self.edit)
        delete.clicked.connect(self.delete)
        entrada.clicked.connect(lambda: self.movimentar(1))
        saida.clicked.connect(lambda: self.movimentar(-1))

        btns.addWidget(add)
        btns.addWidget(edit_btn)
        btns.addWidget(delete)
        btns.addStretch()
        btns.addWidget(entrada)
        btns.addWidget(saida)

        layout.addLayout(btns)

        container.setLayout(layout)
        self.setCentralWidget(container)

        self.carregar_dados()

    def carregar_dados(self):
        filtro = self.search.text().strip()
        dados = self.db.list_all(filtro)

        self.table.setRowCount(len(dados))
        
        # Atualiza contador
        self.contador.setText(f"📊 Total: {len(dados)} peça(s)")

        for i, row in enumerate(dados):
            cols = row.keys()

            def safe(col, default=""):
                return row[col] if col in cols and row[col] is not None else default

            valores = [
                safe("id"),
                safe("nome"),
                safe("marca"),
                safe("modelo"),
                safe("ano"),
                safe("quantidade"),
                safe("local"),
                safe("quem_comprou"),
                safe("quem_vendeu"),
                safe("observacoes"),
                safe("entrada_saida"),
            ]

            for j, val in enumerate(valores):
                item = QTableWidgetItem(str(val))
                item.setFlags(item.flags() & ~Qt.ItemIsEditable)
                
                # Centraliza colunas numéricas
                if j in [0, 4, 5]:  # ID, Ano, Qtd
                    item.setTextAlignment(Qt.AlignCenter)
                
                self.table.setItem(i, j, item)

    def id_selecionado(self):
        row = self.table.currentRow()
        if row < 0:
            return None
        item = self.table.item(row, 0)
        if item is None:
            return None
        try:
            return int(item.text())
        except ValueError:
            return None

    def add(self):
        dlg = PecaDialog(self)
        if dlg.exec():
            try:
                self.db.add(dlg.dados())
                QMessageBox.information(self, "Sucesso", "✅ Peça adicionada com sucesso!")
            except Exception as e:
                QMessageBox.critical(self, "Erro", f"❌ Falha ao adicionar: {e}")
            self.carregar_dados()

    def edit(self):
        peca_id = self.id_selecionado()
        if not peca_id:
            QMessageBox.warning(self, "Aviso", "⚠️ Selecione uma peça.")
            return
        try:
            dados = self.db.get(peca_id)
        except Exception as e:
            QMessageBox.critical(self, "Erro", f"❌ Falha ao buscar dados: {e}")
            return

        dlg = PecaDialog(self, dados)
        if dlg.exec():
            try:
                self.db.update(peca_id, dlg.dados())
                QMessageBox.information(self, "Sucesso", "✅ Peça atualizada com sucesso!")
            except Exception as e:
                QMessageBox.critical(self, "Erro", f"❌ Falha ao atualizar: {e}")
            self.carregar_dados()

    def delete(self):
        peca_id = self.id_selecionado()
        if not peca_id:
            QMessageBox.warning(self, "Aviso", "⚠️ Selecione uma peça.")
            return

        reply = QMessageBox.question(
            self, 
            "Confirmar Exclusão", 
            "🗑️ Tem certeza que deseja excluir esta peça?",
            QMessageBox.Yes | QMessageBox.No
        )
        
        if reply == QMessageBox.Yes:
            try:
                self.db.delete(peca_id)
                QMessageBox.information(self, "Sucesso", "✅ Peça excluída com sucesso!")
            except Exception as e:
                QMessageBox.critical(self, "Erro", f"❌ Falha ao excluir: {e}")
            self.carregar_dados()

    def movimentar(self, delta):
        peca_id = self.id_selecionado()
        if not peca_id:
            QMessageBox.warning(self, "Aviso", "⚠️ Selecione uma peça.")
            return
        try:
            self.db.alterar_quantidade(peca_id, delta)
            tipo = "entrada" if delta > 0 else "saída"
            QMessageBox.information(self, "Sucesso", f"✅ {tipo.capitalize()} registrada com sucesso!")
            self.carregar_dados()
        except Exception as e:
            QMessageBox.critical(self, "Erro", f"❌ {str(e)}")


if __name__ == "__main__":
    app = QApplication(sys.argv)
    win = MainWindow()
    win.showMaximized()
    sys.exit(app.exec())