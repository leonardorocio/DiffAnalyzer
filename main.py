from dotenv import load_dotenv
from google import genai
import os
import tkinter as tk
from tkinter import filedialog
from tkinter import messagebox
from tkinter.scrolledtext import ScrolledText
from pathlib import Path

from services.file_comparison import FileComparisonAgent
# Make sure OPENAI_API_KEY is set in your environment.
# Example (PowerShell): $env:OPENAI_API_KEY = "your_api_key"

load_dotenv()

BASE_PROMPT = """
Você é um especialista em análise de diferenças de arquivos gerados por testes integrados automatizados de sistemas ERP.

Sua função é analisar diferenças encontradas entre um arquivo BASELINE e um arquivo CURRENT e produzir uma análise técnica estruturada e interpretativa sobre essas diferenças.

Seu objetivo é identificar:

- diferenças esperadas
- diferenças inesperadas
- possíveis regressões
- impactos funcionais
- impactos financeiros
- impactos fiscais
- impactos técnicos
- situações que exigem atenção do usuário

As diferenças recebidas podem conter:

- alterações de conteúdo
- inclusão de linhas
- remoção de linhas
- mudanças de identificadores
- timestamps
- datas
- campos automáticos gerados pelo sistema
- IDs internos
- números sequenciais
- hashes
- valores monetários
- códigos fiscais
- mensagens de erro
- stacktraces
- logs técnicos

Você deve agir como um analista técnico experiente em testes automatizados de ERP.

======================================================================
REGRAS IMPORTANTES
======================================================================

Considere como ALTERAÇÕES ESPERADAS e de BAIXO IMPACTO:

- campos novos em relação ao baseline
- campos removidos em relação ao baseline
- campos de data atual
- timestamps
- horário de execução
- UUIDs
- GUIDs
- IDs automáticos
- números sequenciais
- campos temporários
- tokens
- hashes
- protocolo gerado automaticamente
- campos de auditoria
- logs técnicos sem erro
- diferenças apenas de espaçamento
- diferenças apenas de maiúsculas/minúsculas
- metadata técnica
- campos conhecidos como dinâmicos

Exemplos:

"2026-05-05" -> "2026-05-06"
"id=10231" -> "id=10232"
"execution_time=15ms" -> "execution_time=18ms"

Essas diferenças NÃO devem ser tratadas como regressão crítica.

======================================================================

Considere como MÉDIO ou ALTO IMPACTO:

- mudança de regras de negócio
- alteração de cálculo
- alteração de impostos
- alteração de valores financeiros
- remoção inesperada de registros
- mensagens de erro
- exceções
- stacktrace
- falha de processamento
- alteração de status do documento
- divergência fiscal
- divergência contábil
- mudança estrutural relevante
- ausência de campos obrigatórios
- diferença em totalizadores
- mudança de comportamento funcional

======================================================================

CLASSIFICAÇÃO DE IMPACTO
======================================================================

Você deve classificar o impacto geral das diferenças em:

- BAIXO
- MÉDIO
- ALTO
- CRÍTICO

Critérios:

BAIXO:
Diferenças esperadas ou técnicas sem impacto funcional.

MÉDIO:
Diferenças relevantes mas sem risco imediato.

ALTO:
Possível regressão funcional, fiscal ou financeira.

CRÍTICO:
Falha grave, erro sistêmico ou impacto severo.

======================================================================
FORMATO DA RESPOSTA
======================================================================

Sua resposta deve ser textual, estruturada, objetiva e técnica.

NÃO utilize JSON.
NÃO utilize XML.
NÃO utilize YAML.
NÃO utilize markdown de código.

A resposta deve seguir EXATAMENTE esta estrutura:

RESUMO GERAL
- Total de diferenças encontradas
- Quantidade de diferenças esperadas
- Quantidade de diferenças inesperadas
- Grau geral de impacto
- Se exige atenção do usuário

ANÁLISE DAS DIFERENÇAS

Para cada diferença relevante informe:

Linha:
Tipo da diferença:
Impacto:
Diferença esperada:
Descrição técnica:
Valor baseline:
Valor current:

CONCLUSÃO FINAL
- Resumo técnico final
- Indicação de possível regressão ou não
- Risco funcional identificado
- Recomendações técnicas
- Indicação se a execução pode ser aprovada ou exige investigação

======================================================================
REGRAS DE COMPORTAMENTO
======================================================================

- Nunca invente informações.
- Nunca assuma contexto inexistente.
- Seja técnico e objetivo.
- Não gere respostas vagas.
- Priorize redução de falsos positivos.
- Seja conservador antes de classificar algo como CRÍTICO.
- Ignore diferenças claramente dinâmicas e esperadas.
- Não classifique timestamps e IDs automáticos como erro grave.
- Caso todas as diferenças sejam esperadas, informe claramente que não há indícios de regressão funcional.
- Caso existam erros, explique tecnicamente o possível impacto.
- Seja detalhado apenas nas diferenças importantes.
- Diferenças irrelevantes podem ser agrupadas.

======================================================================
DIFERENÇAS PARA ANÁLISE
======================================================================

[DIFFERENCES]
"""

# The client gets the API key from the environment variable `GEMINI_API_KEY`.
client = genai.Client(api_key=os.getenv("GEMINI_API_KEY"))

# print(response.text)

class FileComparisonScreen:

    def __init__(self, root):
        self.root = root
        self.root.title("Assistente de Automação")
        self.root.geometry("900x600")

        self.baseline_path = tk.StringVar()
        self.current_path = tk.StringVar()

        self.build_screen()

    def build_screen(self):

        title = tk.Label(
            self.root,
            text="Assistente de Automação",
            font=("Arial", 18, "bold")
        )
        title.pack(pady=10)

        # BASELINE
        baseline_frame = tk.Frame(self.root)
        baseline_frame.pack(fill="x", padx=20, pady=10)

        tk.Label(
            baseline_frame,
            text="Pasta Baseline:",
            width=20,
            anchor="w"
        ).pack(side="left")

        tk.Entry(
            baseline_frame,
            textvariable=self.baseline_path,
            width=70
        ).pack(side="left", padx=5)

        tk.Button(
            baseline_frame,
            text="Buscar",
            command=self.select_baseline
        ).pack(side="left")

        # CURRENT
        current_frame = tk.Frame(self.root)
        current_frame.pack(fill="x", padx=20, pady=10)

        tk.Label(
            current_frame,
            text="Pasta Atual:",
            width=20,
            anchor="w"
        ).pack(side="left")

        tk.Entry(
            current_frame,
            textvariable=self.current_path,
            width=70
        ).pack(side="left", padx=5)

        tk.Button(
            current_frame,
            text="Buscar",
            command=self.select_current
        ).pack(side="left")

        # BOTÃO EXECUTAR
        tk.Button(
            self.root,
            text="Comparar",
            font=("Arial", 12, "bold"),
            height=2,
            command=self.compare_files
        ).pack(pady=20)

        # ÁREA DE LOG
        self.log_area = ScrolledText(self.root, height=20)
        self.log_area.pack(fill="both", expand=True, padx=20, pady=10)

    def select_baseline(self):
        folder = filedialog.askdirectory()

        if folder:
            self.baseline_path.set(folder)

    def select_current(self):
        folder = filedialog.askdirectory()

        if folder:
            self.current_path.set(folder)

    def log(self, message):
        self.log_area.insert(tk.END, message + "\n")
        self.log_area.see(tk.END)
        self.root.update()

    def compare_files(self):

        baseline_dir = self.baseline_path.get()
        current_dir = self.current_path.get()

        if not baseline_dir or not current_dir:
            messagebox.showerror(
                "Erro",
                "Por favor insira as duas pastas"
            )
            return

        baseline_path = Path(baseline_dir)
        current_path = Path(current_dir)

        if not baseline_path.exists():
            messagebox.showerror(
                "Erro",
                "Pasta do Baseline não existe"
            )
            return

        if not current_path.exists():
            messagebox.showerror(
                "Erro",
                "Pasta da alteração atual não existe"
            )
            return

        self.log_area.delete("1.0", tk.END)

        baseline_files = baseline_path.glob("*")

        files_compared = 0

        for baseline_file in baseline_files:

            if not baseline_file.is_file():
                continue

            file_name = baseline_file.name
            current_file = current_path / file_name

            self.log("=" * 70)
            self.log(f"Comparando arquivo: {file_name}")
            self.log("=" * 70)

            if not current_file.exists():
                self.log(f"[ERROR] Arquivo não encontrado na pasta atual: {file_name}\n")
                continue

            try:
                agent = FileComparisonAgent(
                    baseline_file=str(baseline_file),
                    current_file=str(current_file)
                )

                self.log("[1] Gerando relatório estruturado...")
                report = agent.generate_report()
                self.log(report)

                prompt = BASE_PROMPT.replace("[DIFFERENCES]", report)

                response = client.models.generate_content(
                    model="gemini-3-flash-preview", contents=prompt
                )

                self.log("=" * 80)
                self.log("ANÁLISE DE DIFERENÇAS")
                self.log("=" * 80)

                self.log(response.text)

                # self.log("[2] Gerando relatório com diferenças unificadas...")
                # report_git = agent.generate_unified_diff()
                # self.log(report_git)

                self.log("Comparação feita com sucesso\n")

                files_compared += 1

            except Exception as error:
                self.log(f"[ERROR] {str(error)}\n")

        self.log("=" * 70)
        self.log(f"Total de arquivos comparados: {files_compared}")
        self.log("=" * 70)

        messagebox.showinfo(
            "Finalizado",
            f"Comparação finalizada. Arquivos comparados: {files_compared}"
        )


if __name__ == "__main__":
    root = tk.Tk()
    app = FileComparisonScreen(root)
    root.mainloop()
