from __future__ import annotations
import random
from typing import Dict, List, Optional, Tuple

# =========================================================
# Utilidades de consola (solo presentación, NO lógica)
# =========================================================
def line(char: str = "─", length: int = 50) -> str:
    """Devuelve una línea con 'char' repetido para separar secciones en consola."""
    return char * length

def title(text: str) -> None:
    """Pinta un título centrado con bordes arriba/abajo."""
    print()
    print(line("═", 60))
    print(f"{text:^60}")
    print(line("═", 60))

def subtitle(text: str) -> None:
    """Pinta un subtítulo con una línea separadora."""
    print()
    print(f"► {text}")
    print(line("─", 60))


# =========================================================
# Tipos y constantes de apoyo
# =========================================================
Coord = Tuple[int, int]  # Una coordenada (fila, columna)
DIRECCIONES: List[Coord] = [
    (-1, 0),  # norte
    (1, 0),   # sur
    (0, -1),  # oeste
    (0, 1),   # este
    (-1, -1), # diagonal NO
    (-1, 1),  # diagonal NE
    (1, -1),  # diagonal SO
    (1, 1),   # diagonal SE
]


# =========================================================
# 1) Person: representa a una persona en la matriz
# =========================================================
class Person:
    def __init__(self, pid: str, row: int, col: int, defense: int, infected: bool) -> None:
        """
        pid: identificador como 'p1', 'p2', ...
        row, col: posición actual en la matriz
        defense: puntos de defensa (si llega a 0, se infecta)
        infected: True si ya está infectada
        """
        self.pid: str = pid
        self.row: int = row
        self.col: int = col
        self.defense: int = defense
        self.infected: bool = infected

    def position(self) -> Coord:
        """Retorna la posición actual (fila, columna)."""
        return self.row, self.col

    def move(self, size: int) -> None:
        """
        Mueve la persona una celda al azar (8 direcciones posibles).
        MODO ÚNICO: REBOTAR (si el movimiento sale de la matriz, NO se mueve).
        Ya no existe el modo toroide ni ningún otro modo.
        """
        dr, dc = random.choice(DIRECCIONES)
        nr, nc = self.row + dr, self.col + dc

        # Si el movimiento cae dentro de la matriz, lo aplicamos
        if 0 <= nr < size and 0 <= nc < size:
            self.row, self.col = nr, nc
        # Si no, simplemente "rebota" (se queda en el lugar). No hay else.

    def receive_hit(self, amount: int) -> None:
        """
        Reduce la defensa si NO está infectada.
        Si la defensa cae por debajo de 0, la fijamos en 0.
        """
        if self.infected:
            return
        self.defense -= amount
        if self.defense < 0:
            self.defense = 0

    def become_infected(self) -> None:
        """Marca como infectada y deja defensa en 0."""
        self.infected = True
        self.defense = 0

    def heal(self, base_defense: int) -> None:
        """Cura a la persona (infected=False) y restaura defensa base."""
        self.infected = False
        self.defense = base_defense


# =========================================================
# 2) Grid: representa la matriz y gestiona a las personas en ella
# =========================================================
class Grid:
    def __init__(self, size: int) -> None:
        """
        size: tamaño de la matriz NxN
        persons: diccionario { 'p1': Person(...), ... }
        """
        self.size: int = size
        self.persons: Dict[str, Person] = {}

    def add_person(self, person: Person) -> None:
        """Agrega una persona al diccionario (no controla colisiones)."""
        self.persons[person.pid] = person

    def move_all(self) -> None:
        """Ordena mover a todas las personas 1 paso (con regla de rebotar)."""
        for person in self.persons.values():
            person.move(self.size)

    def persons_by_cell(self) -> Dict[Coord, List[Person]]:
        """
        Agrupa personas por celda para:
        - Detectar colisiones (misma celda)
        - Pintar la matriz
        """
        cells: Dict[Coord, List[Person]] = {}
        for person in self.persons.values():
            pos = person.position()
            cells.setdefault(pos, []).append(person)
        return cells

    def find_by_position(self, row: int, col: int) -> Optional[Person]:
        """
        Busca (la primera) persona exactamente en (row, col).
        Si hay varias, retorna una de ellas (el código de cura usa esta búsqueda).
        """
        for person in self.persons.values():
            if person.row == row and person.col == col:
                return person
        return None


# =========================================================
# 3) InfectionTree: árbol de contagio (quién contagió a quién)
# =========================================================
class InfectionTree:
    def __init__(self) -> None:
        """
        parent: padre (quien contagió) de cada nodo/persona
        children: hijos (a quienes contagió) por cada nodo/persona
        root: paciente cero (raíz del árbol)
        """
        self.parent: Dict[str, Optional[str]] = {}
        self.children: Dict[str, List[str]] = {}
        self.root: Optional[str] = None

    def set_root(self, pid: str) -> None:
        """Define el paciente cero y prepara sus estructuras."""
        self.root = pid
        self.parent[pid] = None
        self.children.setdefault(pid, [])

    def add_infection(self, infector: str, infected: str) -> None:
        """Registra que 'infector' contagió a 'infected'."""
        self.parent[infected] = infector
        self.children.setdefault(infector, []).append(infected)
        self.children.setdefault(infected, [])

    def cure(self, pid: str) -> None:
        """
        Elimina a 'pid' del árbol:
        - Si era raíz: sus hijos pasan a ser nuevas raíces (manejamos usando parent=None;
          aquí, por simplicidad, dejamos root apuntando al primero o None si no hay).
        - Si tenía padre: re-enlazamos sus hijos con el padre.
        """
        if pid not in self.parent:
            return

        parent = self.parent[pid]
        childs = self.children.get(pid, [])

        if parent is None:  # curamos una raíz
            for c in childs:
                self.parent[c] = None
            self.root = childs[0] if childs else None
        else:  # curamos un nodo intermedio
            for c in childs:
                self.parent[c] = parent
                self.children.setdefault(parent, []).append(c)
            # eliminamos 'pid' de la lista de hijos del padre
            self.children[parent] = [x for x in self.children[parent] if x != pid]

        # borramos definitivamente 'pid' de las estructuras
        self.children.pop(pid, None)
        self.parent.pop(pid, None)

    def to_lines(self) -> List[str]:
        """
        Retorna el árbol en formato de líneas con indentación.
        Ejemplo:
        • p4
          • p2
            • p5
          • p7
        """
        lines: List[str] = []

        def dfs(node: str, prefix: str) -> None:
            lines.append(f"{prefix}• {node}")
            for child in self.children.get(node, []):
                dfs(child, prefix + "  ")

        # Puede haber varias raíces si curamos la raíz original
        roots = [p for p, par in self.parent.items() if par is None]
        if not roots:
            return ["(sin contagios)"]
        for r in roots:
            dfs(r, "")
        return lines


# =========================================================
# 4) Simulation: orquesta el movimiento, contagio y presentación
# =========================================================
class Simulation:
    def __init__(
        self,
        size: int,
        people_count: int,
        base_defense: int = 3,
        defense_boost_every: int = 3,
        infection_hit: int = 1,
    ) -> None:
        """
        size: tamaño NxN de la matriz
        people_count: número de personas iniciales
        base_defense: defensa inicial para personas sanas
        defense_boost_every: cada cuántas rondas sube +1 la defensa de sanos
        infection_hit: cuánto reduce de defensa cada contacto con infectados
        """
        self.size: int = size
        self.base_defense: int = base_defense
        self.defense_boost_every: int = defense_boost_every
        self.infection_hit: int = infection_hit
        self.round: int = 0

        self.grid: Grid = Grid(size)
        self.tree: InfectionTree = InfectionTree()

        self._create_initial_people(people_count)

    def _create_initial_people(self, people_count: int) -> None:
        """
        Crea 'people_count' personas en posiciones aleatorias sin repetir celda.
        Luego elige un paciente cero al azar y lo marca como infectado.
        """
        used_positions: set[Coord] = set()
        for i in range(1, people_count + 1):
            while True:
                r = random.randint(0, self.size - 1)
                c = random.randint(0, self.size - 1)
                if (r, c) not in used_positions:
                    used_positions.add((r, c))
                    break
            person = Person(f"p{i}", r, c, self.base_defense, False)
            self.grid.add_person(person)

        # Paciente cero aleatorio
        zero_id = f"p{random.randint(1, people_count)}"
        patient_zero = self.grid.persons[zero_id]
        patient_zero.become_infected()
        self.tree.set_root(zero_id)

    def run_round(self) -> None:
        """
        Ejecuta una ronda:
        1) Mover a todos.
        2) Aplicar contagios por colisión (misma celda).
        3) Cada 'defense_boost_every' rondas, subir defensa a los sanos.
        4) Mostrar el estado en consola.
        """
        self.round += 1
        self.grid.move_all()                # <-- ya no recibe 'mode'
        self._apply_cross_infections()
        if self.round % self.defense_boost_every == 0:
            self._boost_defense()
        self._show_state()

    def _apply_cross_infections(self) -> None:
        """
        Si en una celda hay infectados e individuos sanos:
        - Cada sano recibe 'infection_hit' * (#infectados en la celda).
        - Si su defensa llega a 0, se infecta y se registra en el árbol.
        """
        cells = self.grid.persons_by_cell()
        for coord, persons in cells.items():
            infected = [p for p in persons if p.infected]
            healthy  = [p for p in persons if not p.infected]
            if infected and healthy:
                for h in healthy:
                    hits = len(infected) * self.infection_hit
                    h.receive_hit(hits)
                    if h.defense == 0 and not h.infected:
                        h.become_infected()
                        source = infected[0].pid  # elegimos el primero como "contagiador"
                        self.tree.add_infection(source, h.pid)

    def _boost_defense(self) -> None:
        """Cada cierto número de rondas, aumenta +1 la defensa de los NO infectados."""
        for p in self.grid.persons.values():
            if not p.infected:
                p.defense += 1

    def cure_at(self, row: int, col: int) -> None:
        """
        Cura a la persona encontrada EXACTAMENTE en (row, col).
        - Actualiza árbol (quitar nodo y re-enlazar sus hijos).
        - Restaura defensa base.
        """
        person = self.grid.find_by_position(row, col)
        if person is None:
            print("⚠ No hay persona en esa celda.")
            return
        if not person.infected:
            print(f"ℹ {person.pid} no está infectada.")
            return
        self.tree.cure(person.pid)
        person.heal(self.base_defense)
        print(f"✅ {person.pid} fue curada.")

    def add_person(self, row: int, col: int) -> None:
        """Agrega una nueva persona sana en (row, col)."""
        new_id = f"p{len(self.grid.persons) + 1}"
        person = Person(new_id, row, col, self.base_defense, False)
        self.grid.add_person(person)
        print(f"➕ Se agregó {new_id} en ({row}, {col}).")

    def everyone_infected(self) -> bool:
        """Retorna True si todas las personas están infectadas."""
        return all(p.infected for p in self.grid.persons.values())

    # ---------------------- Presentación en consola ----------------------
    def _show_state(self) -> None:
        """
        Dibuja la matriz como tabla:
        - '·' para vacío
        - 'V#' para sana (V de 'viva')
        - 'R#' para infectada (R de 'roja')
        Si hay varias en la misma celda: 'V2/R4', etc.
        """
        title(f"Ronda {self.round}")
        cells = self.grid.persons_by_cell()

        # Encabezado de columnas
        cell_w = 7
        header = " " * 5 + "".join(f"{c:^{cell_w}}" for c in range(self.size))
        print(header)

        # Borde superior
        top = " " * 4 + "┌" + "┬".join("─" * cell_w for _ in range(self.size)) + "┐"
        print(top)

        # Filas
        for r in range(self.size):
            row_str = f"{r:>2}  │"
            for c in range(self.size):
                persons = cells.get((r, c), [])
                if not persons:
                    content = "·"
                else:
                    labels = [
                        (f"R{p.pid[1:]}" if p.infected else f"V{p.pid[1:]}")
                        for p in persons
                    ]
                    content = "/".join(labels)
                row_str += f"{content:^{cell_w}}│"
            print(row_str)

            # Separador intermedio
            if r < self.size - 1:
                mid = " " * 4 + "├" + "┼".join("─" * cell_w for _ in range(self.size)) + "┤"
                print(mid)

        # Borde inferior
        bottom = " " * 4 + "└" + "┴".join("─" * cell_w for _ in range(self.size)) + "┘"
        print(bottom)

        # Lista de sanos
        subtitle("Personas sanas")
        any_healthy = False
        for p in self.grid.persons.values():
            if not p.infected:
                any_healthy = True
                print(f"  • {p.pid}: defensa={p.defense}")
        if not any_healthy:
            print("  (no hay)")

        # Árbol de contagio
        subtitle("Árbol de contagio")
        for line_ in self.tree.to_lines():
            print("  " + line_)

    # ---------------------- Bucle interactivo ----------------------
    def loop(self) -> None:
        """Bucle principal: corre rondas y ofrece menú en una sola línea."""
        while True:
            self.run_round()

            if self.everyone_infected():
                print("\n💀 Todas las personas están infectadas. Fin de la simulación.")
                break

            print()
            print(line("─", 60))
            opt = input(" [1] Continuar  |  [2] Curar  |  [3] Agregar  |  [4] Salir  →  ").strip()

            if opt == "1":
                continue
            elif opt == "2":
                try:
                    fila = int(input("  Fila: "))
                    col = int(input("  Columna: "))
                    self.cure_at(fila, col)
                except ValueError:
                    print("⚠ Fila/columna inválida.")
            elif opt == "3":
                try:
                    fila = int(input("  Fila nueva: "))
                    col = int(input("  Columna nueva: "))
                    self.add_person(fila, col)
                except ValueError:
                    print("⚠ Fila/columna inválida.")
            elif opt == "4":
                print("Saliendo de la simulación...")
                break
            else:
                print("⚠ Opción no válida, se continúa automáticamente.")


# =========================================================
# 5) main: pide parámetros y lanza la simulación
# =========================================================
def main() -> None:
    """Entrada del programa. Pide semilla, tamaño y número de personas."""
    title("Simulación Resident Evil UDEM (sin toroide)")
    seed_str = input("Semilla (ENTER para aleatoria): ").strip()
    if seed_str != "":
        random.seed(int(seed_str))

    size = int(input("Tamaño de la matriz N: "))
    people = int(input("Número de personas: "))

    sim = Simulation(
        size=size,
        people_count=people,
        base_defense=3,
        defense_boost_every=3,
        infection_hit=8,
    )
    sim.loop()


if __name__ == "__main__":
    main()
