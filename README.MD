## Описание программы

Это приложение позволяет создавать, редактировать и визуализировать графы, а также запускать на них различные алгоритмы. Программа имеет графический интерфейс с холстом для рисования графов и панелью управления.

## Основные функции

### Создание и редактирование графов
- **Левый клик** на пустом месте - создать узел
- **Shift + Левый клик** на узле - начать создание ребра, клик на другом узле - завершить создание
- **Правый клик** на узле или ребре - удалить элемент
- **Клик на ребре** - изменить его вес

### Сохранение и загрузка
- **Сохранить граф** - сохраняет граф в JSON файл с позициями узлов
- **Загрузить граф** - загружает граф из JSON файла
- **Сохранить таблицу смежности** - экспортирует матрицу смежности в текстовый файл
- **Загрузить матрицу** - импортирует граф из матрицы смежности

### Генерация графов
- **Сгенерировать граф для алгоритма** - создает специализированный граф для выбранного алгоритма
- Для каждого алгоритма используется свой генератор с оптимальной структурой

## Описание алгоритмов

### 1. BFS (Обход в ширину)

**Реализация в коде:**
```python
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
```

**Объяснение:**
BFS начинает с выбранной вершины и посещает все соседние вершины прежде чем переходить к следующим уровням. Алгоритм использует очередь для хранения вершин, которые нужно посетить. Сначала обрабатывается стартовая вершина, затем все её соседи, затем соседи соседей и так далее.

**Визуализация:**
- 🟢 **Зеленый** - текущая обрабатываемая вершина
- 🔵 **Синий** - вершина, из которой пришли
- 📝 В лог выводится порядок обхода вершин

---

### 2. DFS (Обход в глубину)

**Реализация в коде:**
```python
def dfs_steps_and_result(start, adj):
    steps = []
    visited = set()
    order = []
    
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
```

**Объяснение:**
DFS начинает с выбранной вершины и движется как можно глубже по одному пути перед тем как вернуться и исследовать другие ветви. Алгоритм использует рекурсию или стек для отслеживания вершин. Каждая вершина помечается как посещенная при первом входе.

**Визуализация:**
- 🟢 **Зеленый** - текущая вершина
- 🔵 **Синий** - вершина, из которой пришли
- 📝 Показывает переходы между вершинами и возвраты

---

### 3. Алгоритм Дейкстры (Кратчайший путь)

**Реализация в коде:**
```python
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
    # Восстановление пути...
```

**Объяснение:**
Алгоритм Дейкстры находит кратчайшие пути от начальной вершины ко всем остальным в графе с неотрицательными весами. Алгоритм поддерживает множество непосещенных вершин и на каждом шаге выбирает вершину с наименьшим известным расстоянием, обновляя расстояния до её соседей.

**Визуализация:**
- 🟢 **Зеленый** - текущая обрабатываемая вершина
- 🔴 **Красный** - найденный кратчайший путь
- 📝 Показывает обновления расстояний и выбор вершин

---

### 4. Алгоритм Краскала (Минимальное остовное дерево)

**Реализация в коде:**
```python
def kruskal_steps_and_result(nodes, edges):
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
    # Формирование результата...
```

**Объяснение:**
Алгоритм Краскала находит минимальное остовное дерево в связном взвешенном графе. Алгоритм сортирует все рёбра по весу и последовательно добавляет их в остов, проверяя чтобы не образовывались циклы. Для проверки циклов используется система непересекающихся множеств.

**Визуализация:**
- 🟢 **Зеленый** - ребро добавлено в остов
- 🟠 **Оранжевый** - рассматриваемое ребро
- 📝 Показывает процесс выбора рёбер и предотвращения циклов

---

### 5. Алгоритм Эдмондса-Карпа (Максимальный поток)

**Реализация в коде:**
```python
def edmonds_karp_steps_and_result(source, sink, adj):
    steps = []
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
            for v in list(capacity[u].keys()):
                if v not in parent and capacity[u][v] - flow[u][v] > 0:
                    parent[v] = u
                    q.append(v)
                    if v == sink:
                        return parent
        return None
    
    total_flow = 0
    
    while True:
        parent = bfs_parent()
        if not parent:
            break
        
        # Находим минимальную пропускную способность на пути
        v = sink
        bottleneck = float('inf')
        path = []
        while parent[v] is not None:
            u = parent[v]
            path.append((u, v))
            bottleneck = min(bottleneck, capacity[u][v] - flow[u][v])
            v = u
        
        # Увеличиваем поток
        v = sink
        while parent[v] is not None:
            u = parent[v]
            flow[u][v] += bottleneck
            flow[v][u] -= bottleneck
            v = u
        
        total_flow += bottleneck
        steps.append({'action': 'flow_update', 'total_flow': total_flow, 
                      'desc': f'Суммарный поток теперь {total_flow}.'})
    
    # Формирование результата...
```

**Объяснение:**
Алгоритм Эдмондса-Карпа находит максимальный поток в ориентированной сети. Алгоритм последовательно находит увеличивающие пути от источника к стоку с помощью BFS и увеличивает поток вдоль этих путей. Процесс продолжается пока существуют пути с положительной остаточной пропускной способностью.

**Визуализация:**
- 🔴 **Красный** - увеличивающий путь
- 🔵 **Синий** - использованные рёбра с потоком
- 📝 Показывает найденные пути и увеличение общего потока

---

## Логика генерации графов

### Общие принципы:
- **BFS/DFS** - создаются обычные неориентированные графы
- **MST** - гарантированно связные графы с древовидной структурой
- **MaxFlow** - ориентированные графы с ярусной структурой (источник → промежуточные вершины → сток)
- **Dijkstra** - связные графы с положительными весами

### Специальные расположения:
- **MST** - вершины располагаются в виде дерева с уровнями
- **MaxFlow** - источник слева, сток справа, остальные вершины распределены по ярусам
- **Обычные графы** - вершины равномерно по кругу

## Сохранение и загрузка

### Формат JSON для графов:
```json
{
  "nodes": [
    {"id": 0, "x": 100, "y": 200},
    {"id": 1, "x": 300, "y": 150}
  ],
  "edges": [
    {"a": 0, "b": 1, "w": 5, "directed": false}
  ]
}
```

### Формат матрицы смежности:
```
0,5,0,0
5,0,3,0
0,3,0,7
0,0,7,0
```

## Управление демонстрацией

- **Шаг дальше** - переход к следующему шагу алгоритма
- **Play/Pause** - автоматическое проигрывание с регулируемой скоростью
- **Показать остовное дерево** - специальная кнопка для визуализации результата MST