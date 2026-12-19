"""Measure connected reference corridors. OSM lanes, not drivable game splines."""
from collections import defaultdict
import heapq
import math
from survey import local

# Waypoints in order. Never connect two non-coincident nodes by proximity.
CORRIDORS = {
    'I-A': ('Гоголя → собор → Синий мост', [1633724391,1616979517,1616979504,1614688670,2513631836,1605127128]),
    'I-B': ('Гороховая → Красный мост', [1633724379,1616979517,2277216505,1607464394,2277216496]),
    'I-C': ('Морская → площадь', [1570574425,2277216505,1614688670]),
    'I-D': ('Вознесенский → площадь', [1629416098,2277495093,1614688670]),
    'C-A': ('Михайловская → Инженерная', [1570463146,21742666,260395811,9951048949]),
    'C-B': ('Казанский мост → Спас → Трёхмостье', [1570574413,307399,7875870629,4424410394]),
    'D-A': ('Садовая → замок → Марсово поле', [9950956454,9951048949,9951048960,9951048961,7874851934]),
    'D-B': ('Нижний Лебяжий → Фонтанка', [7874851934,7874851933,6770620358,6770620357]),
    'D-C': ('Верхний Лебяжий → Прачечный', [5297495251,5297495245,5297495246,5297495249]),
    'D-D': ('Марсово поле → Нева', [7874851934,5297495251]),
    'I-E': ('Невский → Адмиралтейский → Вознесенский', [1631189113,1633724379,1629416098]),
    'LINK': ('Невский · принятая связка', [1631189113,1633724391,1570574425,1570574413,1570463146,9950956454])
}


def network(fs):
    xy, graph = {}, defaultdict(list)
    for f in fs:
        p = f['properties']
        if p['layer'] != 'road':
            continue
        nodes = p['nodes']
        for n, pos in zip(nodes,f['geometry']['coordinates']):
            point = local(pos)
            if xy.setdefault(n,point) != point:
                raise ValueError(f'Inconsistent junction {n}')
        for a,b in zip(nodes,nodes[1:]):
            if a != b:
                length = math.dist(xy[a],xy[b])
                graph[a].append((length,b,p['name']))
                graph[b].append((length,a,p['name']))
    return xy,graph


def segment(graph, a, b):
    queue, seen = [(0,a)], {a:(0,None)}
    while queue:
        d,node = heapq.heappop(queue)
        if node==b:
            path = []
            while node is not None:
                path.append(node)
                node = seen[node][1]
            return path[::-1]
        if d > seen[node][0]:
            continue
        for length,n,_ in graph[node]:
            if n not in seen or d+length < seen[n][0]:
                seen[n]=(d+length,node)
                heapq.heappush(queue,(d+length,n))
    raise ValueError(f'Missing connection {a} to {b}')


def routes(fs):
    xy,graph = network(fs)
    for key,(title,nodes) in CORRIDORS.items():
        path = [nodes[0]]
        for a,b in zip(nodes,nodes[1:]):
            path.extend(segment(graph,a,b)[1:])
        pts = [xy[n] for n in path]
        names = [next(name for _,n,name in graph[a] if n==b) for a,b in zip(path,path[1:])]
        yield dict(id=key, title=title, length_m=round(sum(math.dist(a,b) for a,b in zip(pts,pts[1:])),1),
                   via=list(dict.fromkeys(filter(bool,names))), nodes=path)
