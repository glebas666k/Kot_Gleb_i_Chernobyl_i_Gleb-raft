from ursina import *
from ursina.prefabs.first_person_controller import FirstPersonController
from ursina.shaders import lit_with_shadows_shader
from PIL import Image
import random, math, json, time
from pathlib import Path

# ГЛЕБ КРАФТ 2.0 — оптимизированная версия с чанками.
app = Ursina()
window.title = "Глеб Крафт 2.0"
window.borderless = False
window.fullscreen = False
window.exit_button.visible = False
window.fps_counter.enabled = True
window.color = color.rgb(135, 190, 235)
camera.clip_plane_far = 180

ROOT = Path(__file__).parent
SAVE_DIR = ROOT / "worlds"
TEX_DIR = ROOT / "textures"
SAVE_DIR.mkdir(exist_ok=True)
TEX_DIR.mkdir(exist_ok=True)

BLOCKS = {
    "Трава": (90, 165, 65), "Земля": (125, 82, 48),
    "Камень": (125, 130, 138), "Дерево": (130, 86, 48),
    "Листва": (55, 130, 55), "Песок": (210, 190, 125),
    "Угольная руда": (75, 78, 83), "Железная руда": (170, 135, 105),
    "Алмазная руда": (70, 190, 190), "Доски": (175, 125, 70),
}
ITEMS = ["Трава", "Земля", "Камень", "Дерево", "Листва", "Песок",
         "Угольная руда", "Железная руда", "Алмазная руда", "Доски",
         "Деревянная кирка", "Каменная кирка", "Яблоко", "Мясо"]
HOTBAR = ["Трава", "Земля", "Камень", "Дерево", "Доски", "Песок", "Яблоко"]
inventory = {k: 0 for k in ITEMS}
inventory.update({"Трава": 12, "Земля": 8, "Дерево": 8, "Яблоко": 4})
selected = 0
hotbar_items = HOTBAR[:]
world_blocks = {}
chunks = {}
CHUNK = 8
WORLD_RADIUS = 20
world_seed = random.randint(1, 999999)
game_paused = False
inventory_open = False
craft_open = False
hunger = 100.0
health = 100.0
elapsed = 0.0
day_time = 0.0

# Процедурные пиксельные текстуры: создаются автоматически при первом запуске.
def make_texture(name, base_rgb, seed):
    path = TEX_DIR / (name.replace(" ", "_") + ".png")
    if not path.exists():
        rng = random.Random(seed)
        img = Image.new("RGB", (16, 16))
        px = img.load()
        for y in range(16):
            for x in range(16):
                n = rng.randint(-20, 20)
                px[x, y] = tuple(max(0, min(255, c+n)) for c in base_rgb)
        img.save(path)
    return load_texture(str(path))

textures = {name: make_texture(name, rgb, i*37+world_seed)
            for i, (name, rgb) in enumerate(BLOCKS.items())}

def key3(p):
    return tuple(int(round(v)) for v in p)

def terrain_height(x, z):
    return int(2 + math.sin(x * .20) * 1.6 + math.cos(z * .17) * 1.4)

def chunk_key(x, z):
    return (math.floor(x / CHUNK), math.floor(z / CHUNK))

def put_block(pos, block, rebuild=True):
    p = key3(pos)
    if p in world_blocks:
        return
    world_blocks[p] = block
    if rebuild:
        rebuild_chunk(chunk_key(p[0], p[2]))

def remove_block(pos, rebuild=True):
    p = key3(pos)
    old = world_blocks.pop(p, None)
    if old is not None and rebuild:
        rebuild_chunk(chunk_key(p[0], p[2]))
    return old

# Геометрия чанка: видимые грани соседних кубов объединяются в один Mesh на тип блока.
FACE_DATA = [
    ((0,1,0), [(-.5,.5,-.5),(-.5,.5,.5),(.5,.5,.5),(.5,.5,-.5)]),
    ((0,-1,0), [(-.5,-.5,.5),(-.5,-.5,-.5),(.5,-.5,-.5),(.5,-.5,.5)]),
    ((0,0,1), [(-.5,-.5,.5),(.5,-.5,.5),(.5,.5,.5),(-.5,.5,.5)]),
    ((0,0,-1), [(.5,-.5,-.5),(-.5,-.5,-.5),(-.5,.5,-.5),(.5,.5,-.5)]),
    ((1,0,0), [(.5,-.5,.5),(.5,-.5,-.5),(.5,.5,-.5),(.5,.5,.5)]),
    ((-1,0,0), [(-.5,-.5,-.5),(-.5,-.5,.5),(-.5,.5,.5),(-.5,.5,-.5)])
]

def rebuild_chunk(ck):
    old = chunks.pop(ck, [])
    for ent in old:
        destroy(ent)
    cx, cz = ck
    grouped = {b: ([], [], []) for b in BLOCKS}
    collider_vertices, collider_triangles = [], []
    for (x,y,z), block in list(world_blocks.items()):
        if chunk_key(x,z) != ck:
            continue
        verts, tris, uvs = grouped[block]
        for normal, corners in FACE_DATA:
            nx, ny, nz = normal
            if (x+nx, y+ny, z+nz) in world_blocks:
                continue
            start = len(verts)
            for vx,vy,vz in corners:
                verts.append((x+vx, y+vy, z+vz))
            tris.extend([(start,start+1,start+2),(start,start+2,start+3)])
            uvs.extend([(0,0),(0,1),(1,1),(1,0)])
            cstart = len(collider_vertices)
            collider_vertices.extend([(x+vx,y+vy,z+vz) for vx,vy,vz in corners])
            collider_triangles.extend([(cstart,cstart+1,cstart+2),(cstart,cstart+2,cstart+3)])
    made = []
    for block, (verts,tris,uvs) in grouped.items():
        if not verts:
            continue
        mesh = Mesh(vertices=verts, triangles=tris, uvs=uvs, mode="triangle")
        ent = Entity(model=mesh, texture=textures[block], shader=lit_with_shadows_shader,
                     collider=None)
        made.append(ent)
    if collider_vertices:
        cmesh = Mesh(vertices=collider_vertices, triangles=collider_triangles, mode="triangle")
        collider = Entity(model=cmesh, collider="mesh", visible=False)
        collider.is_chunk_collider = True
        made.append(collider)
    chunks[ck] = made

def build_world():
    random.seed(world_seed)
    for x in range(-WORLD_RADIUS, WORLD_RADIUS+1):
        for z in range(-WORLD_RADIUS, WORLD_RADIUS+1):
            top = terrain_height(x,z)
            for y in range(-9, top+1):
                # Небольшие пещеры и пустоты ниже поверхности.
                cave = y < top-2 and (math.sin(x*.43+y*.71+world_seed%9)*math.cos(z*.39-y*.52) > .72)
                if cave:
                    continue
                if y == top: b = "Трава"
                elif y >= top-2: b = "Земля"
                else:
                    r = random.random()
                    b = "Камень"
                    if r < .025: b = "Угольная руда"
                    elif r < .038: b = "Железная руда"
                    elif y < -4 and r < .041: b = "Алмазная руда"
                world_blocks[(x,y,z)] = b
    # Деревья.
    for _ in range(26):
        x,z = random.randint(-WORLD_RADIUS+2,WORLD_RADIUS-2), random.randint(-WORLD_RADIUS+2,WORLD_RADIUS-2)
        if abs(x)<4 and abs(z)<4: continue
        base = terrain_height(x,z)+1
        for y in range(4): world_blocks[(x,base+y,z)] = "Дерево"
        for dx in range(-2,3):
            for dz in range(-2,3):
                for dy in range(2,5):
                    if abs(dx)+abs(dz)+abs(dy-3) <= 4:
                        world_blocks[(x+dx,base+dy,z+dz)] = "Листва"
    for cx in range(math.floor(-WORLD_RADIUS/CHUNK), math.floor(WORLD_RADIUS/CHUNK)+1):
        for cz in range(math.floor(-WORLD_RADIUS/CHUNK), math.floor(WORLD_RADIUS/CHUNK)+1):
            rebuild_chunk((cx,cz))

build_world()

# Свет и небо.
sun = DirectionalLight()
sun.look_at(Vec3(1,-2,-1))
AmbientLight(color=color.rgba(120,120,135,0.45))
Sky()

player = FirstPersonController(position=(0, terrain_height(0,0)+3, 0), speed=5, jump_height=1.5, gravity=.8)
player.cursor.visible = False
mouse.locked = True

# Животные и монстры — простые существа с облегчённой геометрией.
creatures = []
def spawn_creature(kind, x, z):
    y = terrain_height(x,z)+1
    col = color.rgb(230,230,220) if kind == "Овечка" else color.rgb(80,150,70)
    body = Entity(model="cube", color=col, scale=(.9,.65,.55), position=(x,y+.35,z), collider="box")
    head = Entity(model="cube", color=col, scale=(.4,.4,.4), position=(x,y+.65,z+.42))
    creatures.append({"kind":kind,"body":body,"head":head,"timer":random.uniform(1,3)})
for _ in range(9):
    spawn_creature("Овечка", random.randint(-16,16), random.randint(-16,16))
for _ in range(5):
    spawn_creature("Зомби", random.randint(-16,16), random.randint(-16,16))

# UI.
Text("ГЛЕБ КРАФТ 2.0", parent=camera.ui, x=-.86, y=.46, scale=1.4, color=color.rgb(255,230,70))
help_label = Text("WASD — ходьба | мышь — обзор | ПРОБЕЛ — прыжок | ЛКМ/ПКМ — блоки | K сохранить | L загрузить",
                  parent=camera.ui, x=-.86, y=.405, scale=.68)
hotbar_label = Text("", parent=camera.ui, x=-.86, y=-.46, scale=.78)
selected_label = Text("", parent=camera.ui, x=-.86, y=-.39, scale=.9)
stats_label = Text("", parent=camera.ui, x=.58, y=.46, scale=.8)
panel = Text("", parent=camera.ui, x=-.45, y=.25, scale=.85, background=True, enabled=False)
crosshair = Text("+", parent=camera.ui, origin=(0,0), scale=1.5)

def update_hud():
    hotbar_label.text = "   ".join(f"[{i+1}] {name[:7]}:{inventory.get(name,0)}" for i,name in enumerate(hotbar_items))
    selected_label.text = "Выбрано: " + hotbar_items[selected]
    stats_label.text = f"Здоровье: {int(health)}\nГолод: {int(hunger)}"

def toggle_panel(which):
    global inventory_open, craft_open
    inventory_open = which == "inventory" and not inventory_open
    craft_open = which == "craft" and not craft_open
    panel.enabled = inventory_open or craft_open
    if inventory_open:
        lines = ["ИНВЕНТАРЬ (E — закрыть)"]
        lines += [f"{k}: {v}" for k,v in inventory.items() if v > 0]
        panel.text = "\n".join(lines)
    elif craft_open:
        panel.text = ("КРАФТ (C — закрыть)\n"
                      "V — 1 Дерево -> 4 Доски\n"
                      "B — 3 Доски + 2 Дерево -> деревянная кирка\n"
                      "N — 3 Камень + 2 Дерево -> каменная кирка\n"
                      "F — съесть яблоко или мясо\n"
                      "K — сохранить мир | L — загрузить мир")
    else:
        panel.text = ""

def has_items(recipe):
    return all(inventory.get(k,0) >= v for k,v in recipe.items())

def craft(recipe, result, amount=1):
    global craft_open
    if not has_items(recipe):
        panel.text += "\nНе хватает ресурсов!"
        return
    for k,v in recipe.items(): inventory[k] -= v
    inventory[result] = inventory.get(result,0) + amount
    update_hud()
    toggle_panel("craft")
    craft_open = True
    panel.enabled = True
    panel.text += f"\nСоздано: {result} x{amount}"

def eat_food():
    global hunger
    if inventory.get("Яблоко",0) > 0:
        inventory["Яблоко"] -= 1
        hunger = min(100, hunger+25)
    elif inventory.get("Мясо",0) > 0:
        inventory["Мясо"] -= 1
        hunger = min(100, hunger+35)
    update_hud()

def input(key):
    global selected, mouse
    if key == "escape":
        mouse.locked = not mouse.locked
        player.cursor.visible = not mouse.locked
    if key in ("1","2","3","4","5","6","7"):
        selected = int(key)-1
        update_hud()
    if key == "e":
        toggle_panel("inventory")
    if key == "c":
        toggle_panel("craft")
    if key == "f":
        eat_food()
    if key == "k":
        save_world()
    if key == "l":
        load_world()
    if key == "left mouse down" and mouse.locked:
        hit = raycast(camera.world_position, camera.forward, distance=6, ignore=[player])
        if hit.hit and getattr(hit.entity, "is_chunk_collider", False):
            target = key3(hit.world_point - hit.world_normal*.02)
            block = remove_block(target, rebuild=False)
            if block:
                inventory[block] = inventory.get(block,0)+1
                rebuild_chunk(chunk_key(target[0],target[2]))
                update_hud()
    if key == "right mouse down" and mouse.locked:
        hit = raycast(camera.world_position, camera.forward, distance=6, ignore=[player])
        if hit.hit and getattr(hit.entity, "is_chunk_collider", False):
            place = key3(hit.world_point + hit.world_normal*.02)
            item = hotbar_items[selected]
            if inventory.get(item,0) > 0 and item in BLOCKS and distance(Vec3(place),player.position) > 1.5:
                put_block(place,item)
                inventory[item] -= 1
                update_hud()
    # Быстрые рецепты.
    if key == "v":
        craft({"Дерево":1}, "Доски", 4)
    if key == "b":
        craft({"Доски":3,"Дерево":2}, "Деревянная кирка")
    if key == "n":
        craft({"Камень":3,"Дерево":2}, "Каменная кирка")

update_hud()


def save_world():
    data = {
        "seed": world_seed,
        "blocks": [[x,y,z,b] for (x,y,z),b in world_blocks.items()],
        "inventory": inventory,
        "hunger": hunger,
        "health": health,
        "player": [player.x, player.y, player.z]
    }
    path = SAVE_DIR / "my_world.json"
    path.write_text(json.dumps(data, ensure_ascii=False), encoding="utf-8")
    stats_label.text = "Мир сохранён!"

def load_world():
    global world_seed, hunger, health
    path = SAVE_DIR / "my_world.json"
    if not path.exists():
        stats_label.text = "Сохранения пока нет"
        return
    data = json.loads(path.read_text(encoding="utf-8"))
    for ents in chunks.values():
        for ent in ents: destroy(ent)
    chunks.clear()
    world_blocks.clear()
    world_seed = data.get("seed", world_seed)
    for x,y,z,b in data.get("blocks", []):
        world_blocks[(x,y,z)] = b
    for k in inventory: inventory[k] = int(data.get("inventory",{}).get(k,0))
    hunger = float(data.get("hunger",100))
    health = float(data.get("health",100))
    pos = data.get("player",[0,5,0])
    player.position = Vec3(*pos)
    keys = set(chunk_key(x,z) for x,y,z in world_blocks)
    for ck in keys: rebuild_chunk(ck)
    update_hud()
    stats_label.text = "Мир загружен!"

def update():
    global hunger, health, elapsed, day_time
    dt = time.dt
    elapsed += dt
    day_time += dt * .015
    hunger = max(0, hunger - dt*.18)
    if hunger <= 0:
        health = max(1, health-dt*.25)
    # Существо передвигается изредка; монстры медленно идут к игроку.
    for c in creatures:
        c["timer"] -= dt
        body = c["body"]
        if c["kind"] == "Зомби":
            direction = Vec3(player.x-body.x,0,player.z-body.z)
            if direction.length() > 2:
                direction = direction.normalized()
                body.position += direction * dt*.55
                c["head"].position = body.position + Vec3(0,.3,.42)
        elif c["timer"] <= 0:
            body.x += random.choice([-1,0,1])*.6
            body.z += random.choice([-1,0,1])*.6
            c["timer"] = random.uniform(1,3)
    update_hud()

app.run()
