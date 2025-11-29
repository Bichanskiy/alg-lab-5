# graph_editor.py
# Редактор графов и визуализатор алгоритмов (исправленная полная версия)
# Требует: PyQt5
# Запуск: python graph_editor.py

from PyQt5 import QtWidgets, QtGui, QtCore
import sys, json, random, math, html
from collections import deque, defaultdict


# ------------------ Данные ------------------
class Node:
    def __init__(self, id, x, y):
        self.id = id
        self.x = x
        self.y = y
        self.radius = 20
        self.color = QtGui.QColor(200, 200, 200)


class Edge:
    def __init__(self, a, b, weight=1, directed=False):
        self.a = a
        self.b = b
        self.weight = weight
        self.color = QtGui.QColor(150, 150, 150)
        self.directed = directed


# ------------------ Canvas ------------------
class GraphCanvas(QtWidgets.QWidget):
    node_clicked = QtCore.pyqtSignal(int)
    edge_clicked = QtCore.pyqtSignal(object)
    graph_changed = QtCore.pyqtSignal()

    def __init__(self, parent=None):
        super().__init__(parent)
        self.setMinimumSize(800, 600)
        self.nodes = {}
        self.edges = []
        self.next_id = 0
        self.temp_edge_start = None

    def paintEvent(self, event):
        painter = QtGui.QPainter(self)
        painter.setRenderHint(QtGui.QPainter.Antialiasing)

        # рисуем рёбра
        for e in self.edges:
            if e.a not in self.nodes or e.b not in self.nodes:
                continue
            a = self.nodes[e.a]
            b = self.nodes[e.b]

            # Рисуем линию ребра
            pen = QtGui.QPen(e.color)
            pen.setWidth(3)
            painter.setPen(pen)

            # Вычисляем точку на границе круга для начала и конца линии
            angle = math.atan2(b.y - a.y, b.x - a.x)
            start_x = a.x + a.radius * math.cos(angle)
            start_y = a.y + a.radius * math.sin(angle)
            end_x = b.x - b.radius * math.cos(angle)
            end_y = b.y - b.radius * math.sin(angle)

            # Используем QPointF для передачи координат как float
            painter.drawLine(QtCore.QPointF(start_x, start_y), QtCore.QPointF(end_x, end_y))

            # Рисуем стрелку для ориентированного ребра
            if e.directed:
                self.draw_arrow(painter, start_x, start_y, end_x, end_y, e.color)

            # Подписываем вес
            midx = (start_x + end_x) / 2
            midy = (start_y + end_y) / 2
            painter.setPen(QtGui.QPen(QtGui.QColor(0, 0, 0)))
            painter.drawText(int(midx) - 10, int(midy) - 10, str(e.weight))

        # рисуем узлы
        for n in self.nodes.values():
            brush = QtGui.QBrush(n.color)
            painter.setBrush(brush)
            painter.setPen(QtGui.QPen(QtGui.QColor(0, 0, 0)))
            painter.drawEllipse(QtCore.QPointF(n.x, n.y), n.radius, n.radius)
            painter.drawText(int(n.x) - 6, int(n.y) + 6, str(n.id))

    def draw_arrow(self, painter, x1, y1, x2, y2, color):
        """Рисует стрелку на ориентированном ребре"""
        angle = math.atan2(y2 - y1, x2 - x1)
        arrow_size = 10

        # Вычисляем точку, где заканчивается стрелка
        end_x = x2 - 5 * math.cos(angle)
        end_y = y2 - 5 * math.sin(angle)

        # Рисуем стрелку
        arrow_p1 = QtCore.QPointF(
            end_x - arrow_size * math.cos(angle - math.pi / 6),
            end_y - arrow_size * math.sin(angle - math.pi / 6)
        )
        arrow_p2 = QtCore.QPointF(
            end_x - arrow_size * math.cos(angle + math.pi / 6),
            end_y - arrow_size * math.sin(angle + math.pi / 6)
        )

        pen = QtGui.QPen(color)
        pen.setWidth(3)
        painter.setPen(pen)
        painter.drawLine(QtCore.QPointF(end_x, end_y), arrow_p1)
        painter.drawLine(QtCore.QPointF(end_x, end_y), arrow_p2)

    def mousePressEvent(self, event):
        pos = event.pos()

        if event.button() == QtCore.Qt.RightButton:
            # Удаление узла или ребра по правому клику
            clicked_node = self.node_at(pos.x(), pos.y())
            if clicked_node is not None:
                self.delete_node(clicked_node)
                return

            clicked_edge = self.edge_at(pos.x(), pos.y())
            if clicked_edge is not None:
                self.delete_edge(clicked_edge)
                return

        elif event.button() == QtCore.Qt.LeftButton:
            # Создание узлов и рёбер по левому клику
            clicked = self.node_at(pos.x(), pos.y())
            modifiers = QtWidgets.QApplication.keyboardModifiers()

            if clicked is None:
                nid = self.next_id
                self.nodes[nid] = Node(nid, pos.x(), pos.y())
                self.next_id += 1
                self.graph_changed.emit()
                self.update()
            else:
                if modifiers == QtCore.Qt.ShiftModifier:
                    if self.temp_edge_start is None:
                        self.temp_edge_start = clicked
                    else:
                        a = self.temp_edge_start
                        b = clicked
                        if a != b and not self.edge_exists(a, b):
                            # добавляем одиночное ребро (ориентированное от a к b)
                            self.edges.append(Edge(a, b, 1, True))
                            self.graph_changed.emit()
                        self.temp_edge_start = None
                        self.update()
                else:
                    self.node_clicked.emit(clicked)

    def mouseReleaseEvent(self, event):
        if event.button() == QtCore.Qt.LeftButton:
            pos = event.pos()
            e = self.edge_at(pos.x(), pos.y())
            if e:
                self.edge_clicked.emit(e)

    def delete_node(self, node_id):
        """Удаляет узел и все связанные с ним рёбра"""
        if node_id in self.nodes:
            # Удаляем все рёбра, связанные с этим узлом
            self.edges = [e for e in self.edges if e.a != node_id and e.b != node_id]
            # Удаляем узел
            del self.nodes[node_id]
            self.graph_changed.emit()
            self.update()

    def delete_edge(self, edge):
        """Удаляет ребро"""
        if edge in self.edges:
            self.edges.remove(edge)
            self.graph_changed.emit()
            self.update()

    def node_at(self, x, y):
        for nid, n in self.nodes.items():
            if (n.x - x) ** 2 + (n.y - y) ** 2 <= n.radius ** 2:
                return nid
        return None

    def edge_at(self, x, y):
        for e in self.edges:
            if e.a not in self.nodes or e.b not in self.nodes:
                continue
            a = self.nodes[e.a]
            b = self.nodes[e.b]
            if point_line_distance(x, y, a.x, a.y, b.x, b.y) < 6:
                return e
        return None

    def edge_exists(self, a, b):
        for e in self.edges:
            if e.a == a and e.b == b:
                return True
        return False

    def clear(self):
        self.nodes = {}
        self.edges = []
        self.next_id = 0
        self.temp_edge_start = None
        self.graph_changed.emit()
        self.update()

    def get_adjacency_matrix(self):
        """Возвращает матрицу смежности текущего графа"""
        if not self.nodes:
            return []

        n = max(self.nodes.keys()) + 1
        matrix = [[0] * n for _ in range(n)]

        for edge in self.edges:
            if edge.a < n and edge.b < n:
                matrix[edge.a][edge.b] = edge.weight
                # Для неориентированных графов добавляем симметричное значение
                if not edge.directed:
                    matrix[edge.b][edge.a] = edge.weight

        return matrix


# ------------------ Утилиты ------------------
def point_line_distance(px, py, x1, y1, x2, y2):
    A = px - x1
    B = py - y1
    C = x2 - x1
    D = y2 - y1
    dot = A * C + B * D
    len_sq = C * C + D * D
    param = dot / len_sq if len_sq != 0 else -1
    if param < 0:
        xx = x1
        yy = y1
    elif param > 1:
        xx = x2
        yy = y2
    else:
        xx = x1 + param * C
        yy = y1 + param * D
    dx = px - xx
    dy = py - yy
    return math.hypot(dx, dy)


def build_adj_dict(nodes, edges):
    adj = {nid: {} for nid in nodes}
    for e in edges:
        if e.a in adj:
            adj[e.a][e.b] = e.weight
    return adj


# ------------------ Генераторы ------------------
class TableGenerator:
    @staticmethod
    def generate(n, p=0.3, directed=False, w_min=1, w_max=20):
        mat = [[0] * n for _ in range(n)]
        if directed:
            for i in range(n):
                for j in range(n):
                    if i == j: continue
                    if random.random() < p:
                        mat[i][j] = random.randint(w_min, w_max)
        else:
            for i in range(n):
                for j in range(i + 1, n):
                    if random.random() < p:
                        w = random.randint(w_min, w_max)
                        mat[i][j] = w
                        mat[j][i] = w
        return mat


class UndirectedGenerator:
    def generate(self, n, p, w_min=1, w_max=20):
        return TableGenerator.generate(n, p, directed=False, w_min=w_min, w_max=w_max)


class FlowGenerator:
    def generate(self, n, p, w_min=1, w_max=20):
        # Создаем сеть с ярусной структурой
        mat = [[0] * n for _ in range(n)]

        # Определяем источник и сток
        source = 0
        sink = n - 1

        # Создаем ярусы вершин
        if n <= 2:
            tiers = [[source], [sink]]
        else:
            # Создаем 3-4 яруса
            tier_count = min(4, n - 1)
            tiers = [[] for _ in range(tier_count)]
            tiers[0] = [source]
            tiers[-1] = [sink]

            # Распределяем остальные вершины по ярусам
            remaining = list(range(1, n - 1))
            for i in range(1, tier_count - 1):
                if remaining:
                    count = max(1, min(len(remaining) // (tier_count - i), len(remaining)))
                    tiers[i] = remaining[:count]
                    remaining = remaining[count:]
            if remaining:
                tiers[-2].extend(remaining)

        # Соединяем вершины между соседними ярусами
        for i in range(len(tiers) - 1):
            for u in tiers[i]:
                for v in tiers[i + 1]:
                    if random.random() < p:
                        mat[u][v] = random.randint(w_min, w_max)

        # Добавляем несколько случайных связей между не соседними ярусами
        if len(tiers) > 2:
            max_extra = min(n // 2, 5)
            for _ in range(max_extra):
                i = random.randint(0, len(tiers) - 3)  # Оставляем место для j
                j = random.randint(i + 2, len(tiers) - 1)
                if j < len(tiers) and tiers[i] and tiers[j]:
                    u = random.choice(tiers[i])
                    v = random.choice(tiers[j])
                    mat[u][v] = random.randint(w_min, w_max)

        # Гарантируем наличие хотя бы одного исходящего ребра из источника
        has_out = any(mat[source][j] > 0 for j in range(n))
        if not has_out and n > 1:
            # Добавляем ребро из источника в случайную вершину
            j = random.choice([v for v in range(n) if v != source])
            mat[source][j] = random.randint(w_min, w_max)

        # Гарантируем наличие хотя бы одного входящего ребра в сток
        has_in = any(mat[i][sink] > 0 for i in range(n))
        if not has_in and n > 1:
            # Добавляем ребро из случайной вершины в сток
            i = random.choice([v for v in range(n) if v != sink])
            mat[i][sink] = random.randint(w_min, w_max)

        return mat


class DijkstraGenerator:
    def generate(self, n, p, w_min=1, w_max=20):
        mat = [[0] * n for _ in range(n)]
        # сначала связный каркас
        for i in range(1, n):
            j = random.randint(0, i - 1)
            w = random.randint(w_min, w_max)
            mat[i][j] = w
            mat[j][i] = w
        # добавим дополнительные рёбра
        for i in range(n):
            for j in range(i + 1, n):
                if mat[i][j] == 0 and random.random() < p:
                    w = random.randint(w_min, w_max)
                    mat[i][j] = w
                    mat[j][i] = w
        return mat


class MSTGenerator:
    """Генерирует связный граф для алгоритма MST (не обязательно дерево)"""

    def generate(self, n, p, w_min=1, w_max=20):
        # Сначала создаем связный граф (дерево)
        mat = [[0] * n for _ in range(n)]
        parents = [None] * n
        for i in range(1, n):
            parent = random.randint(0, i - 1)
            parents[i] = parent
            w = random.randint(w_min, w_max)
            mat[i][parent] = w
            mat[parent][i] = w

        # Затем добавляем дополнительные рёбра с вероятностью p
        for i in range(n):
            for j in range(i + 1, n):
                if mat[i][j] == 0 and random.random() < p:
                    w = random.randint(w_min, w_max)
                    mat[i][j] = w
                    mat[j][i] = w

        return mat

    @staticmethod
    def layout_tree_positions(mat, root=0, canvas_width=800, canvas_height=600, level_gap=100):
        n = len(mat)
        children = {i: [] for i in range(n)}
        parent = {i: None for i in range(n)}
        # BFS to set parent/children assuming undirected tree
        levels = {}
        q = deque([root])
        levels[root] = 0
        parent[root] = None
        visited = {root}
        while q:
            u = q.popleft()
            for v in range(n):
                if mat[u][v] != 0 and v not in visited:
                    visited.add(v)
                    parent[v] = u
                    children[u].append(v)
                    levels[v] = levels[u] + 1
                    q.append(v)
        # collect nodes per level
        if not levels:
            return {}
        max_level = max(levels.values())
        level_nodes = [[] for _ in range(max_level + 1)]
        for v, l in levels.items():
            level_nodes[l].append(v)
        positions = {}
        for l, nodes_on_level in enumerate(level_nodes):
            k = len(nodes_on_level)
            if k == 0: continue
            # horizontal spacing: leave margins
            left_margin = 50
            right_margin = 50
            width_available = max(100, canvas_width - left_margin - right_margin)
            spacing = width_available / (k + 1)
            for idx, v in enumerate(nodes_on_level):
                x = int(left_margin + spacing * (idx + 1))
                y = int(50 + l * level_gap)
                positions[v] = (x, y)
        # any unvisited nodes placed at bottom
        for v in range(n):
            if v not in positions:
                positions[v] = (random.randint(60, canvas_width - 60), canvas_height - 60)
        return positions


# ------------------ Алгоритмы (полная реализация) ------------------
def bfs_steps_and_result(start, adj):
    steps = []
    visited = set()
    q = deque()
    order = []
    if start not in adj:
        steps.append({'action': 'done', 'desc': 'Стартовая вершина отсутствует', 'result': {'order': []}})
        return steps
    q.append(start)
    visited.add(start)
    steps.append({'action': 'enqueue', 'node': start, 'desc': f'Запуск BFS из вершины {start}.'})
    while q:
        u = q.popleft()
        order.append(u)
        steps.append({'action': 'dequeue', 'node': u, 'desc': f'Обрабатываем вершину {u} (из очереди).'})
        for v in adj.get(u, {}):
            if v not in visited:
                visited.add(v)
                q.append(v)
                steps.append({'action': 'enqueue', 'node': v, 'from': u,
                              'desc': f'Обнаружена вершина {v} из {u}, добавляем в очередь.'})
    steps.append({'action': 'done', 'desc': 'BFS завершён.', 'result': {'order': order}})
    return steps


def dfs_steps_and_result(start, adj):
    steps = []
    visited = set()
    order = []
    if start not in adj:
        steps.append({'action': 'done', 'desc': 'Стартовая вершина отсутствует', 'result': {'order': []}})
        return steps

    def dfs(u, parent=None):
        visited.add(u)
        order.append(u)
        steps.append({'action': 'visit', 'node': u, 'from': parent, 'desc': f'Входим в вершину {u}.'})
        for v in adj.get(u, {}):
            if v not in visited:
                steps.append({'action': 'tree-edge', 'from': u, 'to': v, 'desc': f'Переходим в {v} из {u}.'})
                dfs(v, u)
            else:
                steps.append({'action': 'back-edge', 'from': u, 'to': v, 'desc': f'Вершина {v} уже посещена (из {u}).'})
        steps.append({'action': 'exit', 'node': u, 'desc': f'Выходим из вершины {u}.'})

    dfs(start)
    steps.append({'action': 'done', 'desc': 'DFS завершён.', 'result': {'order': order}})
    return steps


def edmonds_karp_steps_and_result(source, sink, adj):
    steps = []
    # Инициализируем capacity для всех узлов
    capacity = defaultdict(lambda: defaultdict(int))
    for u in adj:
        for v, c in adj[u].items():
            capacity[u][v] += c

    flow = defaultdict(lambda: defaultdict(int))

    def bfs_parent():
        parent = {source: None}
        q = deque([source])
        while q:
            u = q.popleft()
            for v in list(capacity[u].keys()):  # Явно получаем ключи
                if v not in parent and capacity[u][v] - flow[u][v] > 0:
                    parent[v] = u
                    q.append(v)
                    if v == sink:
                        return parent
        return None

    total_flow = 0

    # Проверяем, есть ли источник и сток в графе
    if source not in adj or sink not in adj:
        steps.append({'action': 'done', 'desc': 'Источник или сток отсутствуют в графе', 'result': {'max_flow': 0}})
        return steps

    while True:
        parent = bfs_parent()
        if not parent:
            break

        v = sink
        bottleneck = float('inf')
        path = []
        while parent[v] is not None:
            u = parent[v]
            path.append((u, v))
            bottleneck = min(bottleneck, capacity[u][v] - flow[u][v])
            v = u

        path.reverse()
        steps.append({'action': 'augment_path', 'path': path, 'bottleneck': bottleneck,
                      'desc': f'Найден увеличивающий путь {path} с пропускной способностью {bottleneck}.'})

        v = sink
        while parent[v] is not None:
            u = parent[v]
            flow[u][v] += bottleneck
            flow[v][u] -= bottleneck  # Обратное ребро
            v = u

        total_flow += bottleneck
        steps.append(
            {'action': 'flow_update', 'total_flow': total_flow, 'desc': f'Суммарный поток теперь {total_flow}.'})

    # Собираем информацию об использованных рёбрах
    used_edges = []
    for u in adj:
        for v in adj[u]:
            if flow[u][v] > 0:
                used_edges.append((u, v, flow[u][v], capacity[u][v]))

    steps.append({
        'action': 'done',
        'total_flow': total_flow,
        'desc': f'Максимальный поток = {total_flow}.',
        'result': {
            'max_flow': total_flow,
            'used_edges': used_edges
        }
    })
    return steps


def kruskal_steps_and_result(nodes, edges):
    # edges: list of tuples (u,v,w)
    steps = []
    parent = {n: n for n in nodes}
    rank = {n: 0 for n in nodes}

    def find(x):
        while parent[x] != x:
            parent[x] = parent[parent[x]]
            x = parent[x]
        return x

    def union(x, y):
        rx, ry = find(x), find(y)
        if rx == ry: return False
        if rank[rx] < rank[ry]:
            parent[rx] = ry
        else:
            parent[ry] = rx
            if rank[rx] == rank[ry]: rank[rx] += 1
        return True

    sorted_edges = sorted(edges, key=lambda t: t[2])
    mst = []
    total_weight = 0

    for u, v, w in sorted_edges:
        steps.append({
            'action': 'consider',
            'edge': (u, v, w),
            'desc': f'Рассматриваем ребро {(u, v)} вес {w}.',
            'highlight_edge': (u, v)
        })

        if union(u, v):
            mst.append((u, v, w))
            total_weight += w
            steps.append({
                'action': 'add',
                'edge': (u, v, w),
                'desc': f'Добавляем ребро {(u, v)} в остов.',
                'highlight_edge': (u, v),
                'highlight_nodes': [u, v]
            })
        else:
            steps.append({
                'action': 'skip',
                'edge': (u, v, w),
                'desc': f'Пропускаем ребро {(u, v)} — создало бы цикл.',
                'highlight_edge': (u, v)
            })

    # Создаем матрицу смежности для MST
    n = len(nodes)
    mst_matrix = [[0] * n for _ in range(n)]
    for u, v, w in mst:
        mst_matrix[u][v] = w
        mst_matrix[v][u] = w

    # Форматируем итоговое дерево для вывода
    mst_tree = defaultdict(list)
    for u, v, w in mst:
        mst_tree[u].append((v, w))
        mst_tree[v].append((u, w))

    tree_description = "Итоговое минимальное остовное дерево:\n"
    for node in sorted(mst_tree.keys()):
        connections = ", ".join([f"{neighbor}({weight})" for neighbor, weight in mst_tree[node]])
        tree_description += f"Вершина {node}: соединена с {connections}\n"
    tree_description += f"\nОбщий вес дерева: {total_weight}"

    steps.append({
        'action': 'done',
        'mst': mst,
        'mst_matrix': mst_matrix,
        'total_weight': total_weight,
        'desc': f'Остов построен, общий вес = {total_weight}.',
        'result': {
            'mst': mst,
            'total_weight': total_weight,
            'tree_description': tree_description,
            'mst_matrix': mst_matrix
        }
    })
    return steps


def dijkstra_steps_and_result(source, target, adj):
    steps = []
    dist = {v: float('inf') for v in adj}
    prev = {v: None for v in adj}
    if source not in adj or target not in adj:
        steps.append({'action': 'done', 'dist': dist, 'path': [], 'desc': 'Источник или цель отсутствуют в графе',
                      'result': {'path': [], 'dist': None}})
        return steps
    dist[source] = 0
    Q = set(adj.keys())
    steps.append({'action': 'init', 'dist': dict(dist), 'desc': 'Инициализация расстояний.'})
    while Q:
        u = min(Q, key=lambda x: dist[x])
        Q.remove(u)
        steps.append({'action': 'visit', 'node': u, 'dist': dist[u],
                      'desc': f'Выбрана вершина {u} с текущим расстоянием {dist[u]}.'})
        if u == target:
            break
        for v, w in adj[u].items():
            alt = dist[u] + w
            steps.append({'action': 'relax_attempt', 'edge': (u, v), 'alt': alt, 'dist_v': dist[v],
                          'desc': f'Пробуем релаксировать {u}->{v}, alt={alt}, старое={dist[v]}.'})
            if alt < dist[v]:
                dist[v] = alt
                prev[v] = u
                steps.append({'action': 'relaxed', 'edge': (u, v), 'newdist': alt,
                              'desc': f'Релаксировали {v}, новое расстояние {alt}.'})
    path = []
    u = target
    if prev.get(u) is not None or u == source:
        while u is not None:
            path.append(u)
            u = prev[u]
        path.reverse()
    steps.append(
        {'action': 'done', 'dist': dist, 'path': path, 'desc': f'Кратчайший путь {path} с длиной {dist.get(target)}.',
         'result': {'path': path, 'dist': dist.get(target)}})
    return steps


# ------------------ Главное окно ------------------
class MainWindow(QtWidgets.QMainWindow):
    def __init__(self):
        super().__init__()
        self.setWindowTitle('Редактор графов и визуализатор алгоритмов')
        self.resize(1300, 820)

        self.steps = []
        self.step_index = 0
        self.selected_algorithm = None
        # генераторы
        self.generators = {
            'BFS': UndirectedGenerator(),
            'DFS': UndirectedGenerator(),
            'MST': MSTGenerator(),
            'Dijkstra': DijkstraGenerator(),
            'MaxFlow': FlowGenerator()
        }
        # таймер для автопроигрыша
        self.play_timer = QtCore.QTimer()
        self.play_timer.timeout.connect(self._autoplay_step)
        self.is_playing = False

        self.init_ui()

    def init_ui(self):
        w = QtWidgets.QWidget()
        h = QtWidgets.QHBoxLayout()
        w.setLayout(h)

        # Холст для рисования графа
        self.canvas = GraphCanvas()
        h.addWidget(self.canvas, 1)

        # Панель управления
        side = QtWidgets.QWidget()
        side_layout = QtWidgets.QVBoxLayout()
        side.setLayout(side_layout)

        # Лог
        self.log = QtWidgets.QTextEdit()
        self.log.setReadOnly(True)
        self.log.setStyleSheet("QTextEdit { background-color: white; color: black; }")

        # Выбор алгоритма
        algorithm_group = QtWidgets.QGroupBox("Алгоритмы")
        algorithm_layout = QtWidgets.QVBoxLayout()
        algorithm_group.setLayout(algorithm_layout)

        self.algorithm_combo = QtWidgets.QComboBox()
        self.algorithm_combo.addItems([
            "BFS (обход в ширину)",
            "DFS (обход в глубину)",
            "Максимальный поток",
            "Минимальное остовное дерево",
            "Кратчайший путь (Дейкстра)"
        ])
        algorithm_layout.addWidget(self.algorithm_combo)

        self.btn_run = QtWidgets.QPushButton('Запустить алгоритм')
        self.btn_run.clicked.connect(self.on_run)
        algorithm_layout.addWidget(self.btn_run)

        # Управление графом
        graph_group = QtWidgets.QGroupBox("Управление графом")
        graph_layout = QtWidgets.QVBoxLayout()
        graph_group.setLayout(graph_layout)

        self.btn_generate_table_file = QtWidgets.QPushButton('Сохранить таблицу смежности')
        self.btn_generate_table_file.clicked.connect(self.on_generate_table_file)
        graph_layout.addWidget(self.btn_generate_table_file)

        self.btn_generate_for_algo = QtWidgets.QPushButton('Сгенерировать граф для алгоритма')
        self.btn_generate_for_algo.clicked.connect(self.on_generate_for_algorithm)
        graph_layout.addWidget(self.btn_generate_for_algo)

        self.btn_load_matrix = QtWidgets.QPushButton('Загрузить матрицу')
        self.btn_load_matrix.clicked.connect(self.on_load_matrix)
        graph_layout.addWidget(self.btn_load_matrix)

        self.btn_save_graph = QtWidgets.QPushButton('Сохранить граф')
        self.btn_save_graph.clicked.connect(self.on_save_graph)
        graph_layout.addWidget(self.btn_save_graph)

        self.btn_load_graph = QtWidgets.QPushButton('Загрузить граф')
        self.btn_load_graph.clicked.connect(self.on_load_graph)
        graph_layout.addWidget(self.btn_load_graph)

        self.btn_clear = QtWidgets.QPushButton('Очистить граф')
        self.btn_clear.clicked.connect(self.on_clear)
        graph_layout.addWidget(self.btn_clear)

        # Управление демонстрацией
        demo_group = QtWidgets.QGroupBox("Демонстрация")
        demo_layout = QtWidgets.QVBoxLayout()
        demo_group.setLayout(demo_layout)

        self.btn_next = QtWidgets.QPushButton('Шаг дальше')
        self.btn_next.clicked.connect(self.on_next)
        demo_layout.addWidget(self.btn_next)

        self.btn_show_mst = QtWidgets.QPushButton('Показать остовное дерево')
        self.btn_show_mst.clicked.connect(self.show_mst_tree)
        self.btn_show_mst.setVisible(False)
        demo_layout.addWidget(self.btn_show_mst)

        # Автопроигрыш
        autoplay_layout = QtWidgets.QHBoxLayout()
        self.play_button = QtWidgets.QPushButton('Play')
        self.play_button.clicked.connect(self.toggle_play)
        autoplay_layout.addWidget(self.play_button)

        self.delay_slider = QtWidgets.QSlider(QtCore.Qt.Horizontal)
        self.delay_slider.setRange(50, 2000)
        self.delay_slider.setValue(500)
        self.delay_label = QtWidgets.QLabel('Задержка (ms): 500')
        self.delay_slider.valueChanged.connect(lambda v: self.delay_label.setText(f'Задержка (ms): {v}'))
        autoplay_layout.addWidget(self.delay_label)
        autoplay_layout.addWidget(self.delay_slider)

        demo_layout.addLayout(autoplay_layout)

        # Добавляем все группы на боковую панель
        side_layout.addWidget(algorithm_group)
        side_layout.addWidget(graph_group)
        side_layout.addWidget(demo_group)
        side_layout.addWidget(QtWidgets.QLabel('Лог:'))
        side_layout.addWidget(self.log)

        h.addWidget(side, 0)

        # Соединения
        self.canvas.edge_clicked.connect(self.on_edge_clicked)
        self.canvas.graph_changed.connect(self.on_graph_changed)

        self.setCentralWidget(w)

    # ------------------ UI handlers ------------------
    def on_graph_changed(self):
        """Обновляем комбобоксы при изменении графа"""
        pass

    def on_edge_clicked(self, edge):
        w, ok = QtWidgets.QInputDialog.getDouble(self, 'Вес ребра', f'Вес для ребра {edge.a}->{edge.b}', edge.weight,
                                                 0.0, 1e9, 2)
        if ok:
            edge.weight = w
            self.canvas.update()
            self.log_message(f'Вес ребра {edge.a}->{edge.b} установлен: <b>{w}</b>')

    def on_clear(self):
        """Очистка графа"""
        self.canvas.clear()
        self.log_message('Граф очищен')

    def on_generate_table_file(self):
        """Сохраняет матрицу смежности текущего графа в файл"""
        if not self.canvas.nodes:
            self.log_message('Граф пуст!', typ='error')
            return

        matrix = self.canvas.get_adjacency_matrix()
        if not matrix:
            self.log_message('Не удалось создать матрицу смежности', typ='error')
            return

        fname, _ = QtWidgets.QFileDialog.getSaveFileName(self, 'Сохранить матрицу смежности', '',
                                                         'Текстовые файлы (*.txt);;CSV (*.csv)')
        if not fname: return

        with open(fname, 'w', encoding='utf-8') as f:
            for row in matrix:
                f.write(','.join(map(str, row)) + '\n')

        self.log_message(f'Матрица смежности сохранена в <b>{fname}</b>')

    def on_generate_for_algorithm(self):
        algorithm_text = self.algorithm_combo.currentText()
        key_map = {
            'BFS (обход в ширину)': 'BFS',
            'DFS (обход в глубину)': 'DFS',
            'Максимальный поток': 'MaxFlow',
            'Минимальное остовное дерево': 'MST',
            'Кратчайший путь (Дейкстра)': 'Dijkstra'
        }
        key = key_map.get(algorithm_text)

        if not key:
            self.log_message('Сначала выберите алгоритм.', typ='error')
            return

        n, ok = QtWidgets.QInputDialog.getInt(self, 'Узлы', 'Число вершин', 8, 2, 200)
        if not ok: return

        p, ok = QtWidgets.QInputDialog.getDouble(self, 'Вероятность ребра', 'Параметр плотности графа (0-1)', 0.4, 0.0,
                                                 1.0, 2)
        if not ok: return

        gen = self.generators.get(key, UndirectedGenerator())

        # Специальная генерация для MaxFlow
        if key == 'MaxFlow':
            mat = gen.generate(n, p)
            # Создаем позиции для ярусного отображения
            positions = {}
            if n <= 2:
                positions[0] = (100, 300)
                if n > 1:
                    positions[1] = (700, 300)
            else:
                # Ярусное расположение: источник слева, сток справа, остальные посередине
                source = 0
                sink = n - 1
                positions[source] = (100, 300)
                positions[sink] = (700, 300)

                # Распределяем остальные вершины по ярусам
                remaining = list(range(1, n - 1))
                tier_count = min(3, len(remaining))
                if tier_count == 0:
                    tier_count = 1
                for i, v in enumerate(remaining):
                    tier = i % tier_count
                    x = 100 + (600 // (tier_count + 1)) * (tier + 1)
                    y = 100 + (400 // max(1, (len(remaining) // tier_count + 1))) * (i // tier_count)
                    positions[v] = (x, y)

            self.load_matrix_from_data(mat, directed=True, fixed_positions=positions)
            self.log_message(f'Сгенерирована ориентированная сеть для MaxFlow (n={n})')
            return

        # специальный случай: MST — связный граф с дополнительными рёбрами
        if key == 'MST':
            mat = gen.generate(n, p)  # MSTGenerator
            positions = MSTGenerator.layout_tree_positions(mat, root=0, canvas_width=self.canvas.width(),
                                                           canvas_height=self.canvas.height(), level_gap=100)
            self.load_matrix_from_data(mat, directed=False, fixed_positions=positions)
            self.log_message(f'Сгенерирован связный граф для MST (n={n})')
            return

        mat = gen.generate(n, p)
        self.load_matrix_from_data(mat, directed=False)
        self.log_message(f'Сгенерирован граф для {algorithm_text} (n={n}, p={p})')

    def on_load_matrix(self):
        fname, _ = QtWidgets.QFileDialog.getOpenFileName(self, 'Открыть матрицу', '',
                                                         'Текстовые файлы (*.txt);;CSV (*.csv)')
        if not fname: return
        mat = []
        with open(fname, 'r', encoding='utf-8') as f:
            for line in f:
                parts = line.strip().split(',')
                if parts and parts[0] != '':
                    # безопасно преобразуем числа (возможны вещественные в файле)
                    mat.append([int(float(x)) for x in parts])
        self.log_message(f'Матрица загружена из <b>{fname}</b>')
        self.load_matrix_from_data(mat)

    def load_matrix_from_data(self, mat, directed=False, fixed_positions=None):
        self.canvas.clear()
        n = len(mat)
        if n == 0:
            return
        # позиции
        if fixed_positions:
            for i in range(n):
                x, y = fixed_positions.get(i, (
                random.randint(60, self.canvas.width() - 60), random.randint(60, self.canvas.height() - 60)))
                self.canvas.nodes[i] = Node(i, int(x), int(y))
            self.canvas.next_id = n
        else:
            cx = self.canvas.width() / 2
            cy = self.canvas.height() / 2
            r = min(cx, cy) - 80
            for i in range(n):
                ang = 2 * math.pi * i / n
                x = int(cx + r * math.cos(ang))
                y = int(cy + r * math.sin(ang))
                self.canvas.nodes[i] = Node(i, x, y)
            self.canvas.next_id = n
        # рёбра
        for i in range(n):
            for j in range(n):
                if mat[i][j] != 0:
                    if not directed and i > j:
                        continue
                    w = mat[i][j]
                    self.canvas.edges.append(Edge(i, j, w, directed))
                    # для визуализации неориентированного графа храним обе дуги (тогда алгоритмы ожидают ориентированные или учитывают матрицу)
                    if not directed and mat[j][i] == w:
                        self.canvas.edges.append(Edge(j, i, w, directed))
        self.canvas.update()

    def on_save_graph(self):
        fname, _ = QtWidgets.QFileDialog.getSaveFileName(self, 'Сохранить граф JSON', '', 'JSON файлы (*.json)')
        if not fname: return
        data = {'nodes': [{'id': n.id, 'x': n.x, 'y': n.y} for n in self.canvas.nodes.values()],
                'edges': [{'a': e.a, 'b': e.b, 'w': e.weight, 'directed': e.directed} for e in self.canvas.edges]}
        with open(fname, 'w', encoding='utf-8') as f:
            json.dump(data, f, ensure_ascii=False, indent=2)
        self.log_message(f'Граф сохранён в <b>{fname}</b>')

    def on_load_graph(self):
        fname, _ = QtWidgets.QFileDialog.getOpenFileName(self, 'Загрузить граф JSON', '', 'JSON файлы (*.json)')
        if not fname: return
        with open(fname, 'r', encoding='utf-8') as f:
            data = json.load(f)
        self.canvas.clear()
        for nd in data.get('nodes', []):
            self.canvas.nodes[int(nd['id'])] = Node(int(nd['id']), int(nd['x']), int(nd['y']))
        self.canvas.next_id = max(self.canvas.nodes.keys()) + 1 if self.canvas.nodes else 0
        for ed in data.get('edges', []):
            self.canvas.edges.append(Edge(int(ed['a']), int(ed['b']), ed.get('w', 1), ed.get('directed', False)))
        self.canvas.update()
        self.log_message(f'Граф загружен из <b>{fname}</b>')

    # ------------------ Запуск алгоритмов ------------------
    def on_run(self):
        algorithm_text = self.algorithm_combo.currentText()
        key_map = {
            'BFS (обход в ширину)': 'BFS',
            'DFS (обход в глубину)': 'DFS',
            'Максимальный поток': 'MaxFlow',
            'Минимальное остовное дерево': 'MST',
            'Кратчайший путь (Дейкстра)': 'Dijkstra'
        }
        self.selected_algorithm = key_map.get(algorithm_text)

        if not self.selected_algorithm:
            self.log_message('Выберите алгоритм.', typ='error')
            return

        # Очищаем лог перед запуском алгоритма
        self.log.clear()

        adj = build_adj_dict(self.canvas.nodes, self.canvas.edges)
        alg = self.selected_algorithm
        self.steps = []

        if alg == 'BFS':
            start, ok = QtWidgets.QInputDialog.getInt(self, 'Стартовая вершина', 'ID стартовой вершины', 0, 0,
                                                      max(0, len(self.canvas.nodes) - 1))
            if not ok: return
            self.steps = bfs_steps_and_result(start, adj)
        elif alg == 'DFS':
            start, ok = QtWidgets.QInputDialog.getInt(self, 'Стартовая вершина', 'ID стартовой вершины', 0, 0,
                                                      max(0, len(self.canvas.nodes) - 1))
            if not ok: return
            self.steps = dfs_steps_and_result(start, adj)
        elif alg == 'MaxFlow':
            source, ok = QtWidgets.QInputDialog.getInt(self, 'Источник', 'ID источника', 0, 0,
                                                       max(0, len(self.canvas.nodes) - 1))
            if not ok: return
            sink, ok = QtWidgets.QInputDialog.getInt(self, 'Сток', 'ID стока', len(self.canvas.nodes) - 1, 0,
                                                     max(0, len(self.canvas.nodes) - 1))
            if not ok: return

            self.steps = edmonds_karp_steps_and_result(source, sink, adj)
        elif alg == 'MST':
            seen = set();
            eds = []
            for e in self.canvas.edges:
                a, b = e.a, e.b
                if (b, a) in seen: continue
                seen.add((a, b));
                eds.append((a, b, e.weight))
            self.steps = kruskal_steps_and_result(list(self.canvas.nodes.keys()), eds)
        elif alg == 'Dijkstra':
            source, ok = QtWidgets.QInputDialog.getInt(self, 'Начальная вершина', 'ID начальной вершины', 0, 0,
                                                       max(0, len(self.canvas.nodes) - 1))
            if not ok: return
            target, ok = QtWidgets.QInputDialog.getInt(self, 'Конечная вершина', 'ID конечной вершины',
                                                       len(self.canvas.nodes) - 1, 0,
                                                       max(0, len(self.canvas.nodes) - 1))
            if not ok: return
            self.steps = dijkstra_steps_and_result(source, target, adj)
        else:
            self.log_message('Неизвестный алгоритм', typ='error')
            return

        self.step_index = 0
        self.log_message('Алгоритм запущен. Нажимайте "Шаг дальше" или используйте Play.')
        self.show_step()

        # Показываем кнопку для MST, если алгоритм завершен
        if self.steps and self.steps[-1].get('result') is not None:
            res = self.steps[-1]['result']
            # Особый вывод для MST
            if alg == 'MST' and 'tree_description' in res:
                self.log_message('<b>--- Итог алгоритма ---</b>')
                self.log_message(res['tree_description'])
                self.btn_show_mst.setVisible(True)
            elif alg == 'MaxFlow' and 'used_edges' in res:
                self.log_message('<b>--- Итог алгоритма ---</b>')
                self.log_message(f'Максимальный поток: {res["max_flow"]}')
                self.log_message('Использованные рёбра:')
                for u, v, flow, capacity in res['used_edges']:
                    self.log_message(f'  {u} -> {v}: поток {flow}/{capacity}')
                # Подсвечиваем использованные рёбра
                self.highlight_used_edges(res['used_edges'])
            else:
                pretty = json.dumps(res, ensure_ascii=False, indent=2)
                self.log_message('<b>--- Итог алгоритма ---</b>')
                self.log_pre(pretty)

    def on_next(self):
        if not self.steps:
            self.log_message('Нет активных шагов. Сначала запустите алгоритм.', typ='error')
            return
        self.step_index += 1
        if self.step_index >= len(self.steps):
            self.step_index = len(self.steps) - 1
            self.log_message('Достигнут последний шаг')
            if self.is_playing:
                self.toggle_play()
        self.show_step()

    def show_step(self):
        if not self.steps: return
        self.step_index = max(0, min(self.step_index, len(self.steps) - 1))
        s = self.steps[self.step_index]
        # выводим красиво
        self.log_message(f"Шаг {self.step_index + 1}/{len(self.steps)}: {html.escape(s.get('desc', ''))}")
        # сброс цветов
        for n in self.canvas.nodes.values(): n.color = QtGui.QColor(200, 200, 200)
        for e in self.canvas.edges: e.color = QtGui.QColor(150, 150, 150)

        # Подсветки для разных алгоритмов
        if s.get('node') is not None:
            nid = s['node']
            if nid in self.canvas.nodes: self.canvas.nodes[nid].color = QtGui.QColor(100, 200, 100)
        if s.get('from') is not None:
            nid = s['from']
            if nid in self.canvas.nodes: self.canvas.nodes[nid].color = QtGui.QColor(100, 180, 230)
        if s.get('path') is not None:
            path = s['path']
            for i in range(len(path) - 1):
                a, b = path[i], path[i + 1]
                for e in self.canvas.edges:
                    if e.a == a and e.b == b: e.color = QtGui.QColor(255, 100, 100)
        if s.get('edge') is not None and isinstance(s['edge'], tuple):
            a, b = s['edge'][0], s['edge'][1]
            for e in self.canvas.edges:
                if e.a == a and e.b == b: e.color = QtGui.QColor(255, 150, 0)
        if s.get('path') is not None and s.get('bottleneck') is not None:
            for a, b in s['path']:
                for e in self.canvas.edges:
                    if e.a == a and e.b == b: e.color = QtGui.QColor(180, 20, 20)

        # Специальная подсветка для MST
        if s.get('highlight_edge') is not None:
            a, b = s['highlight_edge']
            for e in self.canvas.edges:
                if (e.a == a and e.b == b) or (e.a == b and e.b == a):
                    if s['action'] == 'add':
                        e.color = QtGui.QColor(0, 200, 0)  # Зеленый для добавленных рёбер
                    else:
                        e.color = QtGui.QColor(255, 150, 0)  # Оранжевый для рассматриваемых

        if s.get('highlight_nodes') is not None:
            for nid in s['highlight_nodes']:
                if nid in self.canvas.nodes:
                    if s['action'] == 'add':
                        self.canvas.nodes[nid].color = QtGui.QColor(100, 255, 100)  # Светло-зеленый
                    else:
                        self.canvas.nodes[nid].color = QtGui.QColor(255, 200, 100)  # Светло-оранжевый

        self.canvas.update()

    def show_mst_tree(self):
        """Показать минимальное остовное дерево"""
        if not self.steps or self.selected_algorithm != 'MST':
            return

        # Находим последний шаг с результатом MST
        last_step = None
        for step in reversed(self.steps):
            if step.get('action') == 'done' and 'mst_matrix' in step:
                last_step = step
                break

        if last_step:
            mst_matrix = last_step['mst_matrix']
            # Создаем позиции для дерева
            positions = MSTGenerator.layout_tree_positions(
                mst_matrix,
                root=0,
                canvas_width=self.canvas.width(),
                canvas_height=self.canvas.height(),
                level_gap=100
            )
            # Загружаем MST как новый граф
            self.load_matrix_from_data(mst_matrix, directed=False, fixed_positions=positions)
            self.log_message('<b>Отображено минимальное остовное дерево</b>')

            # Подсвечиваем все рёбра дерева
            for e in self.canvas.edges:
                e.color = QtGui.QColor(0, 200, 0)  # Зеленый цвет для рёбер MST
            for n in self.canvas.nodes.values():
                n.color = QtGui.QColor(100, 255, 100)  # Светло-зеленый для вершин MST
            self.canvas.update()

    def highlight_used_edges(self, used_edges):
        """Подсветить использованные рёбра в алгоритме максимального потока"""
        for u, v, flow, capacity in used_edges:
            for e in self.canvas.edges:
                if e.a == u and e.b == v:
                    if flow > 0:
                        e.color = QtGui.QColor(0, 150, 255)  # Синий для использованных рёбер
                    break

    # ------------------ Автопроигрыш ------------------
    def toggle_play(self):
        if not self.steps:
            self.log_message('Нет шагов для проигрывания. Запустите алгоритм.', typ='error')
            return
        if self.is_playing:
            self.play_timer.stop()
            self.play_button.setText('Play')
            self.is_playing = False
            self.log_message('Автопроигрыш приостановлен')
        else:
            interval = self.delay_slider.value()
            self.play_timer.start(interval)
            self.play_button.setText('Pause')
            self.is_playing = True
            self.log_message(f'Автопроигрыш запущен (интервал {interval} ms)')

    def _autoplay_step(self):
        if self.step_index >= len(self.steps) - 1:
            self.toggle_play()
            return
        self.step_index += 1
        self.show_step()

    # ------------------ Логгирование ------------------
    def log_message(self, text, typ='info'):
        color = {'info': 'black', 'error': 'red', 'success': 'green'}.get(typ, 'black')
        html_text = f'<div style="color:{color}; margin-bottom:6px;">{text}</div>'
        self.log.insertHtml(html_text)
        # Добавляем перенос строки
        self.log.insertPlainText('\n')
        self.log.verticalScrollBar().setValue(self.log.verticalScrollBar().maximum())

    def log_pre(self, text):
        # экранируем и помещаем в <pre>
        escaped = html.escape(text)
        html_text = f'<pre style="background:#f7f7f7;padding:8px;border-radius:6px;border:1px solid #ddd;color:black;">{escaped}</pre>'
        self.log.insertHtml(html_text)
        # Добавляем перенос строки
        self.log.insertPlainText('\n')
        self.log.verticalScrollBar().setValue(self.log.verticalScrollBar().maximum())


# ------------------ Запуск ------------------
def main():
    app = QtWidgets.QApplication(sys.argv)
    w = MainWindow()
    w.show()
    sys.exit(app.exec_())


if __name__ == '__main__':
    main()