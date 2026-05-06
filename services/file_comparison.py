import difflib
from pathlib import Path
from dataclasses import dataclass
from typing import List


@dataclass
class Difference:
    line_number: int
    baseline: str
    current: str
    diff_type: str


class FileComparisonAgent:
    """
    Agente simples para comparação de arquivos texto.
    """

    def __init__(self, baseline_file: str, current_file: str):
        self.baseline_path = Path(baseline_file)
        self.current_path = Path(current_file)

    def read_file(self, path: Path) -> List[str]:
        """
        Lê o arquivo e retorna as linhas.
        """
        if not path.exists():
            raise FileNotFoundError(f"Arquivo não encontrado: {path}")

        with open(path, "r", encoding="utf-8") as file:
            return file.readlines()

    def compare(self) -> List[Difference]:
        """
        Compara os arquivos linha por linha.
        """
        baseline_lines = self.read_file(self.baseline_path)
        current_lines = self.read_file(self.current_path)

        differences = []

        max_lines = max(len(baseline_lines), len(current_lines))

        for index in range(max_lines):
            baseline = (
                baseline_lines[index].rstrip("\n")
                if index < len(baseline_lines)
                else ""
            )

            current = (
                current_lines[index].rstrip("\n")
                if index < len(current_lines)
                else ""
            )

            if baseline != current:

                if baseline == "":
                    diff_type = "Adicionado"

                elif current == "":
                    diff_type = "Removido"

                else:
                    diff_type = "Modificado"

                differences.append(
                    Difference(
                        line_number=index + 1,
                        baseline=baseline,
                        current=current,
                        diff_type=diff_type
                    )
                )

        return differences

    def generate_report(self) -> str:
        """
        Gera relatório textual das diferenças e retorna como string.
        """
        differences = self.compare()

        report_lines = []

        if not differences:
            return "Nenhuma diferença encontrada."

        report_lines.append("=" * 80)
        report_lines.append("RELATÓRIO DE DIFERENÇAS")
        report_lines.append("=" * 80)
        report_lines.append(f"Baseline: {str(self.baseline_path)}")
        report_lines.append(f"Atual: {str(self.current_path)}")

        for diff in differences:
            report_lines.append(f"\nLinha: {diff.line_number}")
            report_lines.append(f"Tipo : {diff.diff_type}")
            report_lines.append(f"Base : {diff.baseline}")
            report_lines.append(f"Atual: {diff.current}")

        report_lines.append("\n" + "=" * 80)
        report_lines.append(f"Total de diferenças: {len(differences)}")
        report_lines.append("=" * 80)

        return "\n".join(report_lines)


    def generate_unified_diff(self) -> str:
        """
        Gera diff estilo Git e retorna como string.
        """
        baseline_lines = self.read_file(self.baseline_path)
        current_lines = self.read_file(self.current_path)

        diff = difflib.unified_diff(
            baseline_lines,
            current_lines,
            fromfile=str(self.baseline_path),
            tofile=str(self.current_path),
            lineterm=""
        )

        return "\n".join(diff)
