import sys
from datetime import datetime

from PySide6.QtCore import Qt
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
)

# 🔹 importa a classe Database do arquivo separado
from database import Database


class PecaDialog(QDialog):
    def __init__(self, parent=None, dados=None):
        super().__init__(parent)

        self.db = parent.db  # acesso ao banco pra pegar sugestões

        self.setWindowTitle("Cadastrar Peça" if dados is None else "Editar Peça")
        self.resize(350, 200)

        form = QFormLayout()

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

        self._config_autocomplete()

        form.addRow("Nome:", self.nome)
        form.addRow("Marca:", self.marca)
        form.addRow("Modelo:", self.modelo)
        form.addRow("Ano:", self.ano)
        form.addRow("Quantidade:", self.quantidade)
        form.addRow("Local:", self.local)
        form.addRow("Quem comprou:", self.comprou)
        form.addRow("Quem vendeu:", self.vendeu)
        form.addRow("Observações:", self.obs)

        btns = QHBoxLayout()
        salvar = QPushButton("Salvar")
        cancelar = QPushButton("Cancelar")

        salvar.clicked.connect(self.on_salvar)
        cancelar.clicked.connect(self.reject)

        btns.addWidget(salvar)
        btns.addWidget(cancelar)

        layout = QVBoxLayout()
        layout.addLayout(form)
        layout.addLayout(btns)
        self.setLayout(layout)

        if dados:
            self.carregar(dados)

    def _config_autocomplete(self):
        nomes = self.db.get_distinct_values("nome")
        marcas = self.db.get_distinct_values("marca")
        modelos = self.db.get_distinct_values("modelo")
        locais = self.db.get_distinct_values("local")
        comprou_list = self.db.get_distinct_values("quem_comprou")
        vendeu_list = self.db.get_distinct_values("quem_vendeu")

        self._set_completer(self.nome, nomes)
        self._set_completer(self.marca, marcas)
        self._set_completer(self.modelo, modelos)
        self._set_completer(self.local, locais)
        self._set_completer(self.comprou, comprou_list)
        self._set_completer(self.vendeu, vendeu_list)

    def _set_completer(self, line_edit, items):
        completer = QCompleter(items)
        completer.setCaseSensitivity(Qt.CaseInsensitive)
        completer.setFilterMode(Qt.MatchContains)
        line_edit.setCompleter(completer)

    def on_salvar(self):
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

    def carregar(self, d):
        self.nome.setText(d["nome"])
        self.marca.setText(d["marca"] or "")
        self.modelo.setText(d["modelo"] or "")
        self.ano.setValue(d["ano"] or 2000)
        self.quantidade.setValue(d["quantidade"] or 0)
        self.local.setText(d["local"] or "")
        self.comprou.setText(d["quem_comprou"] or "")
        self.vendeu.setText(d["quem_vendeu"] or "")
        self.obs.setPlainText(d["observacoes"] or "")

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
        self.setWindowTitle("Sistema de Estoque - Oficina")
        self.resize(1000, 600)

        self.db = Database()

        layout = QVBoxLayout()

        search_layout = QHBoxLayout()
        self.search = QLineEdit()
        self.search.setPlaceholderText("Buscar por nome, marca, modelo ou local...")
        btn_buscar = QPushButton("Buscar")
        btn_buscar.clicked.connect(self.carregar_dados)
        search_layout.addWidget(self.search)
        search_layout.addWidget(btn_buscar)

        layout.addLayout(search_layout)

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
        header.setSectionResizeMode(QHeaderView.Stretch)

        layout.addWidget(self.table)

        btns = QHBoxLayout()
        add = QPushButton("Adicionar")
        edit = QPushButton("Editar")
        delete = QPushButton("Excluir")
        entrada = QPushButton("Entrada (+)")
        saida = QPushButton("Saída (-)")

        add.clicked.connect(self.add)
        edit.clicked.connect(self.edit)
        delete.clicked.connect(self.delete)
        entrada.clicked.connect(lambda: self.movimentar(1))
        saida.clicked.connect(lambda: self.movimentar(-1))

        btns.addWidget(add)
        btns.addWidget(edit)
        btns.addWidget(delete)
        btns.addWidget(entrada)
        btns.addWidget(saida)

        layout.addLayout(btns)

        container = QWidget()
        container.setLayout(layout)
        self.setCentralWidget(container)

        self.carregar_dados()

    def carregar_dados(self):
        filtro = self.search.text().strip()
        dados = self.db.list_all(filtro)

        self.table.setRowCount(len(dados))
        for i, row in enumerate(dados):
            for j, key in enumerate(row.keys()):
                self.table.setItem(i, j, QTableWidgetItem(str(row[key])))

    def id_selecionado(self):
        row = self.table.currentRow()
        if row < 0:
            return None
        return int(self.table.item(row, 0).text())

    def add(self):
        dlg = PecaDialog(self)
        if dlg.exec():
            self.db.add(dlg.dados())
            self.carregar_dados()

    def edit(self):
        peca_id = self.id_selecionado()
        if not peca_id:
            QMessageBox.warning(self, "Aviso", "Selecione uma peça.")
            return
        dados = self.db.get(peca_id)

        dlg = PecaDialog(self, dados)
        if dlg.exec():
            self.db.update(peca_id, dlg.dados())
            self.carregar_dados()

    def delete(self):
        peca_id = self.id_selecionado()
        if not peca_id:
            QMessageBox.warning(self, "Aviso", "Selecione uma peça.")
            return

        if QMessageBox.question(self, "Confirmar", "Excluir peça?") == QMessageBox.Yes:
            self.db.delete(peca_id)
            self.carregar_dados()

    def movimentar(self, delta):
        peca_id = self.id_selecionado()
        if not peca_id:
            QMessageBox.warning(self, "Aviso", "Selecione uma peça.")
            return
        try:
            self.db.alterar_quantidade(peca_id, delta)
            self.carregar_dados()
        except Exception as e:
            QMessageBox.critical(self, "Erro", str(e))


if __name__ == "__main__":
    app = QApplication(sys.argv)
    win = MainWindow()
    win.showMaximized()
    sys.exit(app.exec())

