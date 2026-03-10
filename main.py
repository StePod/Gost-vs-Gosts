import pygame, random, math, time, os

pygame.init()
screen = pygame.display.set_mode((0,0), pygame.FULLSCREEN)
WIDTH, HEIGHT = screen.get_size()
clock = pygame.time.Clock()

# =================== IMAGES ===================
hero_right = pygame.image.load("images/hero_right.png").convert_alpha()
hero_left = pygame.transform.flip(hero_right, True, False)
enemy_img = pygame.image.load("images/enemy.png").convert_alpha()
enemy_right = enemy_img
enemy_left = pygame.transform.flip(enemy_img, True, False)
boss_img = pygame.image.load("images/boss.png").convert_alpha()
boss2_img = pygame.image.load("images/boss2.png").convert_alpha()
shot_img = pygame.image.load("images/shot.png").convert_alpha()
buff_imgs = {
    1: pygame.image.load("images/buff1.png").convert_alpha(),
    2: pygame.image.load("images/buff2.png").convert_alpha(),
    3: pygame.image.load("images/buff3.png").convert_alpha()
}
backgrounds = []
for i in range(1,11):
    path = f"images/background{i}.png"
    if os.path.exists(path):
        backgrounds.append(pygame.image.load(path).convert())

# =================== FONTS ===================
font = pygame.font.SysFont(None,36)
big_font = pygame.font.SysFont(None,90)

# =================== PLAYER ===================
PLAYER_SPEED = 6
PLAYER_MAX_HP = 100
PLAYER_DAMAGE = 50
player = pygame.Rect(WIDTH//2, HEIGHT//2,50,50)
player_hp = PLAYER_MAX_HP
player_damage = PLAYER_DAMAGE
player_dir = "right"
last_shot = 0
SHOT_COOLDOWN = 0.6
buff1_active = False

# =================== ENEMIES ===================
ENEMY_HP = 100
ENEMY_SPEED = 2
ENEMY_SHOOT_CD = 2
enemies = []
last_enemy_shot = 0

# =================== BOSSES ===================
boss = None
BOSS_HP = 500
last_boss_shot = 0
boss_move_speed = 1.5
boss_last_splash = 0
BOSS_SPLASH_CD = 20
boss2 = None
BOSS2_HP = BOSS_HP*3
boss2_angle = 0
boss2_last_splash = 0
last_boss2_shot = 0

# =================== SHOTS ===================
SHOT_SPEED = 12
shots = []

# =================== BUFFS ===================
BUFF_SPAWN_TIME = 15
buffs = []
buff_angle = {}
last_buff_spawn = 0
last_buff_text = ""
last_buff_text_time = 0

BUFF_NAMES = {1:"Ружьё",2:"Аптечка",3:"Граната"}

# =================== LEVEL ===================
level = 1
MAX_LEVEL = 10

# =================== SPAWN ENEMIES/BOSS ===================
def spawn_enemies():
    global boss,boss2,enemies
    enemies.clear()
    boss = None
    boss2 = None
    if level==5:
        rect = boss_img.get_rect()
        boss={"rect":pygame.Rect(WIDTH//2-rect.width//2,HEIGHT//4,rect.width,rect.height),
              "hp":BOSS_HP}
    elif level==10:
        rect = boss2_img.get_rect()
        boss2={"rect":pygame.Rect(WIDTH//2-rect.width//2,HEIGHT//4,rect.width,rect.height),
               "hp":BOSS2_HP}
    else:
        count=6+level
        radius=220
        for i in range(count):
            angle=i*(2*math.pi/count)
            x=player.centerx+math.cos(angle)*radius
            y=player.centery+math.sin(angle)*radius
            enemies.append({"rect":pygame.Rect(x,y,50,50),
                            "hp":ENEMY_HP,"angle":angle,"dir":"right"})

# =================== PLAYER ===================
def move_player():
    global player_dir
    keys=pygame.key.get_pressed()
    dx=dy=0
    if keys[pygame.K_a]: dx-=PLAYER_SPEED; player_dir="left"
    if keys[pygame.K_d]: dx+=PLAYER_SPEED; player_dir="right"
    if keys[pygame.K_w]: dy-=PLAYER_SPEED
    if keys[pygame.K_s]: dy+=PLAYER_SPEED
    player.x+=dx; player.y+=dy
    player.clamp_ip(pygame.Rect(0,0,WIDTH,HEIGHT))

# =================== ENEMY AI ===================
def move_enemies():
    count=len(enemies)
    if count==0: return
    radius=220
    for i,enemy in enumerate(enemies):
        target_angle=i*(2*math.pi/count)
        enemy["angle"]+=(target_angle-enemy["angle"])*0.05
        tx=player.centerx+math.cos(enemy["angle"])*radius
        ty=player.centery+math.sin(enemy["angle"])*radius
        dx=tx-enemy["rect"].centerx
        dy=ty-enemy["rect"].centery
        dist=max(1,math.hypot(dx,dy))
        mx=dx/dist*ENEMY_SPEED
        my=dy/dist*ENEMY_SPEED
        enemy["rect"].x+=mx
        enemy["rect"].y+=my
        enemy["dir"]="right" if mx>0 else "left"

# =================== ENEMY SHOOT ===================
def enemies_shoot():
    global last_enemy_shot
    now = time.time()
    if now-last_enemy_shot<ENEMY_SHOOT_CD: return
    for e in enemies:
        dx = player.centerx - e["rect"].centerx
        dy = player.centery - e["rect"].centery
        dist = max(1, math.hypot(dx, dy))
        vx = dx / dist * SHOT_SPEED
        vy = dy / dist * SHOT_SPEED
        angle = math.degrees(math.atan2(-vy, vx))
        shots.append({"rect":pygame.Rect(e["rect"].centerx,e["rect"].centery,12,12),
                      "vx":vx,"vy":vy,"angle":angle,"owner":"enemy"})
    last_enemy_shot = now

# =================== BOSS1 AI ===================
def move_boss():
    if not boss: return
    dx=player.centerx-boss["rect"].centerx
    dy=player.centery-boss["rect"].centery
    dist=max(1,math.hypot(dx,dy))
    boss["rect"].x+=dx/dist*boss_move_speed
    boss["rect"].y+=dy/dist*boss_move_speed

def boss_shoot():
    global last_boss_shot
    if not boss: return
    now=time.time()
    if now-last_boss_shot<2: return
    base=math.atan2(player.centery-boss["rect"].centery,
                    player.centerx-boss["rect"].centerx)
    for s in [-0.4,-0.2,0,0.2,0.4]:
        ang=base+s
        vx=math.cos(ang)*SHOT_SPEED
        vy=math.sin(ang)*SHOT_SPEED
        shots.append({"rect":pygame.Rect(boss["rect"].centerx,boss["rect"].centery,16,16),
                      "vx":vx,"vy":vy,"angle":math.degrees(-ang),"owner":"enemy"})
    last_boss_shot=now

def boss_splash_attack():
    global boss_last_splash
    if not boss: return
    now=time.time()
    if now-boss_last_splash<20: return
    for i in range(12):
        angle=i*(2*math.pi/12)
        vx=math.cos(angle)*SHOT_SPEED
        vy=math.sin(angle)*SHOT_SPEED
        shots.append({"rect":pygame.Rect(boss["rect"].centerx,boss["rect"].centery,16,16),
                      "vx":vx,"vy":vy,"angle":math.degrees(-angle),"owner":"enemy"})
    boss_last_splash=now

# =================== BOSS2 AI ===================
def move_boss2():
    global boss2_angle
    if not boss2: return
    boss2_angle+=0.02
    radius=150
    boss2["rect"].centerx=WIDTH//2+math.cos(boss2_angle)*radius
    boss2["rect"].centery=HEIGHT//2+math.sin(boss2_angle)*radius

def boss2_shoot():
    global last_boss2_shot
    if not boss2: return
    now=time.time()
    if now-last_boss2_shot<2: return
    dx = player.centerx - boss2["rect"].centerx
    dy = player.centery - boss2["rect"].centery
    dist = max(1, math.hypot(dx, dy))
    vx = dx / dist * SHOT_SPEED
    vy = dy / dist * SHOT_SPEED
    angle = math.degrees(math.atan2(-vy, vx))
    # выпускаем 5 пуль одновременно
    for s in [-0.2,-0.1,0,0.1,0.2]:
        ang = math.atan2(dy, dx)+s
        vx = math.cos(ang)*SHOT_SPEED
        vy = math.sin(ang)*SHOT_SPEED
        shots.append({"rect":pygame.Rect(boss2["rect"].centerx,boss2["rect"].centery,16,16),
                      "vx":vx,"vy":vy,"angle":math.degrees(-ang),"owner":"enemy"})
    last_boss2_shot = now

def boss2_splash_attack():
    global boss2_last_splash
    if not boss2: return
    now=time.time()
    if now-boss2_last_splash<20: return
    for i in range(12):
        angle=i*(2*math.pi/12)
        vx=math.cos(angle)*SHOT_SPEED
        vy=math.sin(angle)*SHOT_SPEED
        shots.append({"rect":pygame.Rect(boss2["rect"].centerx,boss2["rect"].centery,16,16),
                      "vx":vx,"vy":vy,"angle":math.degrees(-angle),"owner":"enemy"})
    boss2_last_splash=now

# =================== PLAYER SHOOT ===================
def player_shoot():
    global last_shot
    if pygame.mouse.get_pressed()[0]:
        now=time.time()
        if now-last_shot>=SHOT_COOLDOWN:
            mx,my=pygame.mouse.get_pos()
            dx=mx-player.centerx
            dy=my-player.centery
            dist=max(1,math.hypot(dx,dy))
            vx=dx/dist*SHOT_SPEED
            vy=dy/dist*SHOT_SPEED
            angle=math.degrees(math.atan2(-vy,vx))
            shots.append({"rect":pygame.Rect(player.centerx,player.centery,16,16),
                          "vx":vx,"vy":vy,"angle":angle,"owner":"player"})
            last_shot=now

# =================== UPDATE SHOTS ===================
def update_shots():
    global player_hp
    for s in shots[:]:
        s["rect"].x+=s["vx"]
        s["rect"].y+=s["vy"]
        if s["owner"]=="player":
            for e in enemies:
                if s["rect"].colliderect(e["rect"]):
                    e["hp"]-=player_damage if not buff1_active else 100
                    shots.remove(s)
                    break
            if boss and s["rect"].colliderect(boss["rect"]):
                boss["hp"]-=player_damage if not buff1_active else 100
                shots.remove(s)
            if boss2 and s["rect"].colliderect(boss2["rect"]):
                boss2["hp"]-=player_damage if not buff1_active else 100
                shots.remove(s)
        elif s["owner"]=="enemy":
            if s["rect"].colliderect(player):
                player_hp-=10
                shots.remove(s)
        if not screen.get_rect().colliderect(s["rect"]):
            shots.remove(s)

# =================== BUFFS ===================
def spawn_buff():
    global last_buff_spawn
    now=time.time()
    if now-last_buff_spawn>BUFF_SPAWN_TIME:
        x=random.randint(50,WIDTH-50)
        y=random.randint(50,HEIGHT-50)
        b=random.randint(1,3)
        buff={"rect":pygame.Rect(x,y,32,32),"type":b}
        buffs.append(buff)
        buff_angle[id(buff)]=0
        last_buff_spawn=now

def check_buff_pickup():
    global player_hp, player_damage, buff1_active, last_buff_text, last_buff_text_time
    for buff in buffs[:]:
        if player.colliderect(buff["rect"]):
            t=buff["type"]
            if t==1: buff1_active=True
            elif t==2: player_hp=PLAYER_MAX_HP
            elif t==3:
                for e in enemies: e["hp"]/=2
                if boss: boss["hp"]/=2
                if boss2: boss2["hp"]/=2
            last_buff_text=f"Подобран {BUFF_NAMES[t]}"
            last_buff_text_time=time.time()
            buffs.remove(buff)
            if id(buff) in buff_angle: del buff_angle[id(buff)]

# =================== DRAW ===================
def draw():
    bg = backgrounds[level-1] if level-1<len(backgrounds) else pygame.Surface((WIDTH, HEIGHT))
    bg = pygame.transform.scale(bg, (WIDTH, HEIGHT))  # фон растянут
    screen.blit(bg, (0,0))

    # игрок
    img = hero_right if player_dir=="right" else hero_left
    screen.blit(img,player)
    hp_width = int(50*player_hp/PLAYER_MAX_HP)
    pygame.draw.rect(screen,(255,0,0),(player.x,player.y-10,hp_width,5))

    # враги
    for e in enemies:
        img = enemy_right if e["dir"]=="right" else enemy_left
        screen.blit(img,e["rect"])
        e_hp_width = int(50*e["hp"]/ENEMY_HP)
        pygame.draw.rect(screen,(255,0,0),(e["rect"].x,e["rect"].y-10,e_hp_width,5))

    # боссы
    if boss:
        screen.blit(boss_img,boss["rect"])
        boss_hp_width=int(50*boss["hp"]/BOSS_HP)
        pygame.draw.rect(screen,(255,0,0),(boss["rect"].x,boss["rect"].y-10,boss_hp_width,5))
    if boss2:
        rotated = pygame.transform.rotate(boss2_img,boss2_angle*180/math.pi)
        r=rotated.get_rect(center=boss2["rect"].center)
        screen.blit(rotated,r)
        boss2_hp_width=int(50*boss2["hp"]/BOSS2_HP)
        pygame.draw.rect(screen,(255,0,0),(boss2["rect"].x,boss2["rect"].y-10,boss2_hp_width,5))

    # пули
    for s in shots:
        rotated = pygame.transform.rotate(shot_img,s["angle"])
        screen.blit(rotated,s["rect"])

    # баффы
    for b in buffs:
        buff_angle[id(b)]+=3
        rotated=pygame.transform.rotate(buff_imgs[b["type"]],buff_angle[id(b)])
        r=rotated.get_rect(center=b["rect"].center)
        screen.blit(rotated,r)

    # уровень
    lvl_text = font.render(f"LEVEL: {level}",True,(255,0,0))
    screen.blit(lvl_text,(10,10))
    # бафф текст
    if last_buff_text!="" and time.time()-last_buff_text_time<2:
        text = font.render(last_buff_text,True,(255,255,0))
        screen.blit(text,(WIDTH//2-50,50))
    pygame.display.flip()

# =================== MAIN LOOP ===================
spawn_enemies()
running=True
while running:
    clock.tick(60)
    for e in pygame.event.get():
        if e.type==pygame.QUIT: running=False
        if e.type==pygame.KEYDOWN and e.key==pygame.K_ESCAPE: running=False

    move_player()
    move_enemies()
    move_boss()
    move_boss2()
    player_shoot()
    enemies_shoot()
    boss_shoot()
    boss_splash_attack()
    boss2_shoot()
    boss2_splash_attack()
    update_shots()
    spawn_buff()
    check_buff_pickup()
    enemies=[e for e in enemies if e["hp"]>0]
    if boss and boss["hp"]<=0: boss=None
    if boss2 and boss2["hp"]<=0: boss2=None

    if not enemies and boss is None and boss2 is None:
        if level<MAX_LEVEL:
            level+=1
            player_hp=PLAYER_MAX_HP
            player_damage=PLAYER_DAMAGE
            buff1_active=False
            buffs.clear()
            buff_angle.clear()
            spawn_enemies()
        else:
            screen.blit(big_font.render("YOU WIN!",True,(255,0,0)),(WIDTH//2-200,HEIGHT//2))
            pygame.display.flip()
            pygame.time.delay(4000)
            break

    if player_hp<=0:
        screen.blit(big_font.render("YOU DIE!",True,(255,0,0)),(WIDTH//2-200,HEIGHT//2))
        pygame.display.flip()
        pygame.time.delay(3000)
        level=1
        player_hp=PLAYER_MAX_HP
        spawn_enemies()

    draw()

pygame.quit()
