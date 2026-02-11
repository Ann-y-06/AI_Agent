import pygame
import sys
import random
import lmstudio as lms

# --- НАЛАШТУВАННЯ AI ---
MODEL_NAME = "qwen/qwen3-vl-8b" 

print(f"Connecting to LM Studio model: {MODEL_NAME}...")
try:
    model = lms.llm(MODEL_NAME)
    print("AI Agent connected successfully!")
except Exception as e:
    print(f"Error connecting to LM Studio: {e}")
    sys.exit()

# --- НАЛАШТУВАННЯ ГРИ ---
pygame.init()

TILE_SIZE = 40
GRID_WIDTH = 15
GRID_HEIGHT = 10
WIDTH = GRID_WIDTH * TILE_SIZE
HEIGHT = GRID_HEIGHT * TILE_SIZE + 100 

screen = pygame.display.set_mode((WIDTH, HEIGHT))
pygame.display.set_caption("Smart AI Agent")

# Кольори
WHITE = (240, 240, 240)
BLUE = (50, 100, 255)       
GOLD = (255, 215, 0)        
GRAY = (80, 80, 80)      
BLACK = (0, 0, 0)
GREEN = (50, 150, 50)
RED = (200, 50, 50)

font = pygame.font.SysFont(None, 36)
small_font = pygame.font.SysFont(None, 24)

# Карта
LEVEL_MAP = [
    [1,1,1,1,1,1,1,1,1,1,1,1,1,1,1],
    [1,0,0,0,0,0,1,0,0,0,0,0,0,0,1],
    [1,0,1,1,0,0,1,0,1,1,1,0,1,0,1],
    [1,0,0,0,0,0,0,0,0,0,1,0,1,0,1],
    [1,1,0,1,1,1,0,1,1,0,1,0,0,0,1],
    [1,0,0,0,0,0,0,0,1,0,0,0,1,0,1],
    [1,0,1,1,1,0,1,0,1,1,1,0,1,0,1],
    [1,0,0,0,1,0,0,0,0,0,0,0,0,0,1],
    [1,0,1,0,0,0,1,1,1,0,1,1,0,0,1],
    [1,1,1,1,1,1,1,1,1,1,1,1,1,1,1],
]

player_x, player_y = 1, 1
score = 0
ai_status = "Thinking..."
last_move_result = "None"

def spawn_coin():
    while True:
        x = random.randint(0, GRID_WIDTH - 1)
        y = random.randint(0, GRID_HEIGHT - 1)
        if LEVEL_MAP[y][x] == 0 and (x, y) != (player_x, player_y):
            return x, y

coin_x, coin_y = spawn_coin()

def get_distance(x1, y1, x2, y2):
    return abs(x1 - x2) + abs(y1 - y2)

# --- РОЗУМНА ЛОГІКА ---
def get_smart_move(px, py, cx, cy, grid):
    # 1. Знаходимо всі БЕЗПЕЧНІ ходи (щоб не битися об стіну)
    safe_moves = []
    
    # Перевіряємо кожну сторону
    if grid[py-1][px] == 0: safe_moves.append("UP")
    if grid[py+1][px] == 0: safe_moves.append("DOWN")
    if grid[py][px-1] == 0: safe_moves.append("LEFT")
    if grid[py][px+1] == 0: safe_moves.append("RIGHT")
    
    # Якщо ми в глухому куті (теоретично неможливо на цій карті, але про всяк випадок)
    if not safe_moves:
        return None, "Stuck"

    # 2. Визначаємо, які з безпечних ходів ведуть ДО монети (Best Moves)
    best_moves = []
    current_dist = get_distance(px, py, cx, cy)
    
    for move in safe_moves:
        test_x, test_y = px, py
        if move == "UP": test_y -= 1
        elif move == "DOWN": test_y += 1
        elif move == "LEFT": test_x -= 1
        elif move == "RIGHT": test_x += 1
        
        # Якщо відстань зменшується - це хороший хід
        if get_distance(test_x, test_y, cx, cy) < current_dist:
            best_moves.append(move)
            
    # Формуємо підказку для AI
    hint = ""
    if best_moves:
        hint = f"RECOMMENDED moves (get closer): {best_moves}"
    else:
        # Якщо прямий шлях заблокований стіною
        hint = "Direct path blocked. You need to go AROUND. Pick any SAFE move."

    safe_moves_str = ", ".join(safe_moves)

    # --- ПРОМПТ ---
    prompt = f"""
    You are a pathfinding robot in a grid.
    
    Current Position: ({px}, {py})
    Target Coin: ({cx}, {cy})
    
    AVAILABLE SAFE MOVES (No Walls): [{safe_moves_str}]
    {hint}
    
    TASK:
    1. Look at the AVAILABLE SAFE MOVES.
    2. Choose one that moves you towards the coin.
    3. If the direct path is blocked, choose a move to bypass the wall.
    
    RESPONSE:
    Respond with exactly ONE word from the safe list.
    """
    
    try:
        response = model.respond(prompt)
        move = str(response).strip().upper()
        
        # Перевіряємо, чи повернув AI допустимий хід
        if "LEFT" in move and "LEFT" in safe_moves: return "LEFT", "AI"
        if "RIGHT" in move and "RIGHT" in safe_moves: return "RIGHT", "AI"
        if "UP" in move and "UP" in safe_moves: return "UP", "AI"
        if "DOWN" in move and "DOWN" in safe_moves: return "DOWN", "AI"
        
        # Якщо AI написав дурницю - беремо випадковий безпечний хід
        return random.choice(safe_moves), "Random (AI Failed)"
        
    except Exception as e:
        print(f"Error: {e}")
        return random.choice(safe_moves), "Error"

running = True
game_active = True

while running:
    for event in pygame.event.get():
        if event.type == pygame.QUIT:
            running = False
            sys.exit()

    if game_active:
        screen.fill(WHITE)
        
        # Малюємо карту
        for y in range(GRID_HEIGHT):
            for x in range(GRID_WIDTH):
                rect = pygame.Rect(x*TILE_SIZE, y*TILE_SIZE, TILE_SIZE, TILE_SIZE)
                if LEVEL_MAP[y][x] == 1:
                    pygame.draw.rect(screen, GRAY, rect)
                else:
                    pygame.draw.rect(screen, WHITE, rect)
                    pygame.draw.rect(screen, BLACK, rect, 1)

        pygame.draw.circle(screen, GOLD, (coin_x*TILE_SIZE + TILE_SIZE//2, coin_y*TILE_SIZE + TILE_SIZE//2), TILE_SIZE//4)
        pygame.draw.rect(screen, BLUE, (player_x*TILE_SIZE, player_y*TILE_SIZE, TILE_SIZE, TILE_SIZE))

        # UI
        score_text = font.render(f"Score: {score}", True, BLACK)
        screen.blit(score_text, (10, 10))
        
        status_text = small_font.render(f"Last Move: {ai_status} | Result: {last_move_result}", True, BLACK)
        screen.blit(status_text, (10, HEIGHT - 50))

        pygame.display.flip()

        # --- ХІД ---
        ai_status = "Thinking..."
        pygame.time.delay(50) 
        
        # Отримуємо хід
        move_direction, source = get_smart_move(player_x, player_y, coin_x, coin_y, LEVEL_MAP)
        ai_status = move_direction
        last_move_result = source
        
        dx, dy = 0, 0
        if move_direction == "LEFT": dx = -1
        elif move_direction == "RIGHT": dx = 1
        elif move_direction == "UP": dy = -1
        elif move_direction == "DOWN": dy = 1

        new_x = player_x + dx
        new_y = player_y + dy
        
        # Виконуємо хід (перевірка на стіну вже була в get_smart_move, але для надійності)
        if LEVEL_MAP[new_y][new_x] == 0:
            player_x, player_y = new_x, new_y
            score -= 1
        else:
            # Сюди ми майже ніколи не повинні потрапляти
            print("CRITICAL ERROR: AI tried to hit a wall anyway")

        # Збір монети
        if player_x == coin_x and player_y == coin_y:
            score += 100
            coin_x, coin_y = spawn_coin()
            print("Coin Collected!")

    else:
        pass

pygame.quit()