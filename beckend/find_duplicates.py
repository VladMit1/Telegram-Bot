import ast
import os
from collections import defaultdict


class FunctionNormalizer(ast.NodeTransformer):
    """Очищает AST функции от имени, декораторов и докстрингов для сравнения логики."""
    def __init__(self, ignore_var_names=False):
        self.ignore_var_names = ignore_var_names

    def visit_FunctionDef(self, node):
        node.name = "func"
        node.decorator_list = []
        # Удаляем docstring, если он есть
        if (
            node.body
            and isinstance(node.body[0], ast.Expr)
            and isinstance(node.body[0].value, ast.Constant)
            and isinstance(node.body[0].value.value, str)
        ):
            node.body = node.body[1:]
        return self.generic_visit(node)

    def visit_Name(self, node):
        if self.ignore_var_names and isinstance(node.ctx, (ast.Store, ast.Load)):
            node.id = "var"
        return node

    def visit_arg(self, node):
        if self.ignore_var_names:
            node.arg = "arg"
        return node


def scan_project(root_dir=".", min_lines=4):
    exact_logic = defaultdict(list)
    structural_logic = defaultdict(list)

    skip_dirs = {"venv", ".venv", "__pycache__", ".git", "node_modules", "env"}

    for root, dirs, files in os.walk(root_dir):
        dirs[:] = [d for d in dirs if d not in skip_dirs]

        for file in files:
            if not file.endswith(".py") or file == os.path.basename(__file__):
                continue

            filepath = os.path.join(root, file)
            try:
                with open(filepath, "r", encoding="utf-8") as f:
                    source = f.read()
                tree = ast.parse(source, filename=filepath)
            except Exception as e:
                print(f"⚠️ Пропущен {filepath}: {e}")
                continue

            for node in ast.walk(tree):
                if isinstance(node, (ast.FunctionDef, ast.AsyncFunctionDef)):
                    # Пропускаем совсем мелкие функции-заглушки
                    end_lineno = getattr(node, "end_lineno", node.lineno)
                    if (end_lineno - node.lineno + 1) < min_lines:
                        continue

                    location = f"{filepath}:{node.lineno} -> def {node.name}()"

                    # 1. Точное совпадение тела (одинаковые имена переменных и вызовы)
                    tree_exact = ast.parse(ast.unparse(node)).body[0]
                    norm_exact = FunctionNormalizer(ignore_var_names=False).visit(tree_exact)
                    exact_logic[ast.dump(norm_exact)].append(location)

                    # 2. Структурное совпадение (одинаковый алгоритм, но разные имена переменных)
                    tree_struct = ast.parse(ast.unparse(node)).body[0]
                    norm_struct = FunctionNormalizer(ignore_var_names=True).visit(tree_struct)
                    structural_logic[ast.dump(norm_struct)].append(location)

    print("=" * 60)
    print("🔴 1. ПОЛНЫЕ ДУБЛИКАТЫ ЛОГИКИ (совпадают код и переменные):")
    print("=" * 60)
    found_exact = False
    for _, locations in exact_logic.items():
        if len(locations) > 1:
            found_exact = True
            print("\nНайдена группа дубликатов:")
            for loc in locations:
                print(f"  • {loc}")
    if not found_exact:
        print("Полных дубликатов не найдено.")

    print("\n" + "=" * 60)
    print("🟡 2. ПОХОЖИЕ ПО СТРУКТУРЕ (скопированы и переименованы переменные):")
    print("=" * 60)
    found_struct = False
    exact_sets = {tuple(locs) for locs in exact_logic.values() if len(locs) > 1}

    for _, locations in structural_logic.items():
        if len(locations) > 1 and tuple(locations) not in exact_sets:
            found_struct = True
            print("\nНайдена похожая группа:")
            for loc in locations:
                print(f"  • {loc}")
    if not found_struct:
        print("Дополнительных структурных дубликатов не найдено.")


if __name__ == "__main__":
    scan_project(".")