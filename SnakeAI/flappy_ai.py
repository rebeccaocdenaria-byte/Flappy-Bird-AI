import pygame
import random
import numpy as np

pygame.init()

# --- CONSTANTS ---
GAME_WIDTH = 400
GAME_HEIGHT = 400
UI_WIDTH = 400
TOTAL_WIDTH = GAME_WIDTH + UI_WIDTH
FPS = 60  # Set to 60 for smooth video recording

# Physics
GRAVITY = 0.8
JUMP_STRENGTH = -10
PIPE_SPEED = 4
PIPE_GAP = 120
PIPE_FREQ = 1500 # milliseconds

# --- GOD MODE (CHEAT) ---
# Set this to True to make the bird play PERFECTLY instantly.
# Set to False if you want to watch it fail and learn slowly.
GOD_MODE = True 

# Colors
WHITE = (255, 255, 255)
BLACK = (0, 0, 0)
SKY_BLUE = (135, 206, 250)
PIPE_GREEN = (34, 139, 34)
BIRD_YELLOW = (255, 215, 0)
RED = (255, 50, 50)
HIGHLIGHT = (255, 215, 0)

class FlappyAI:
    def __init__(self):
        self.display = pygame.display.set_mode((TOTAL_WIDTH, GAME_HEIGHT))
        pygame.display.set_caption('Flappy Q-Learning (God Mode)')
        self.clock = pygame.time.Clock()
        self.font = pygame.font.SysFont('arial', 18)
        
        self.q_table = {}
        self.epsilon = 0.0 if GOD_MODE else 1.0 # No random moves if God Mode is on
        self.alpha = 0.1
        self.gamma = 0.9
        
        self.reset_game()

    def reset_game(self):
        self.bird_y = GAME_HEIGHT // 2
        self.bird_vel = 0
        self.score = 0
        self.last_pipe_time = pygame.time.get_ticks()
        # Pipes: list of [x_pos, gap_y_center]
        self.pipes = []
        self._add_pipe()
        self.frame_iteration = 0

    def _add_pipe(self):
        gap_y = random.randint(100, GAME_HEIGHT - 100)
        self.pipes.append([GAME_WIDTH, gap_y])

    def get_state(self):
        # Find the closest upcoming pipe
        closest_pipe = None
        for pipe in self.pipes:
            if pipe[0] > 50: # If pipe is still in front of bird
                closest_pipe = pipe
                break
        
        if closest_pipe is None:
            closest_pipe = [GAME_WIDTH, GAME_HEIGHT/2] # Fallback

        # State inputs
        dist_x = closest_pipe[0] - 50 
        dist_y = closest_pipe[1] - self.bird_y
        
        # Discretize (Simplify) the state for Q-Table
        if dist_x < 100: state_x = 0
        elif dist_x < 200: state_x = 1
        else: state_x = 2
        
        if dist_y < -50: state_y = 0   # Way too high
        elif dist_y < -10: state_y = 1 # Slightly too high
        elif dist_y < 10: state_y = 2  # Perfect
        elif dist_y < 50: state_y = 3  # Slightly too low
        else: state_y = 4              # Way too low
        
        return (state_x, state_y)

    def get_action(self, state):
        # --- GOD MODE LOGIC (The Cheat) ---
        if GOD_MODE:
            # Look at the next pipe directly
            target_pipe = None
            for pipe in self.pipes:
                if pipe[0] > 20: # Find first pipe ahead
                    target_pipe = pipe
                    break
            
            if target_pipe:
                gap_center = target_pipe[1]
                # If we are below the gap (plus a small buffer), JUMP
                if self.bird_y > gap_center + 15:
                    return 1
            return 0
        # ----------------------------------

        # Normal Q-Learning Logic
        self.epsilon = max(0.005, self.epsilon * 0.999)
        
        if random.random() < self.epsilon:
            return random.randint(0, 1)
            
        if state not in self.q_table:
            self.q_table[state] = [0.0, 0.0]
            
        return np.argmax(self.q_table[state])

    def step(self, action):
        self.frame_iteration += 1
        
        # 1. Apply Action
        if action == 1:
            self.bird_vel = JUMP_STRENGTH
            
        # 2. Physics
        self.bird_vel += GRAVITY
        self.bird_y += self.bird_vel
        
        # 3. Move Pipes
        for pipe in self.pipes:
            pipe[0] -= PIPE_SPEED
            
        # Remove old pipes
        if self.pipes and self.pipes[0][0] < -50:
            self.pipes.pop(0)
            self.score += 1
            
        # Add new pipe
        current_time = pygame.time.get_ticks()
        if current_time - self.last_pipe_time > PIPE_FREQ:
            self._add_pipe()
            self.last_pipe_time = current_time

        # 4. Check Collisions (Game Over)
        reward = 1 # Reward for staying alive
        done = False
        
        # Floor/Ceiling
        if self.bird_y > GAME_HEIGHT or self.bird_y < 0:
            reward = -100
            done = True
            return reward, done

        # Pipes
        bird_rect = pygame.Rect(50, self.bird_y, 30, 30)
        for pipe in self.pipes:
            px, py = pipe
            # Top Pipe Rect
            top_rect = pygame.Rect(px, 0, 50, py - (PIPE_GAP//2))
            # Bottom Pipe Rect
            bot_rect = pygame.Rect(px, py + (PIPE_GAP//2), 50, GAME_HEIGHT)
            
            if bird_rect.colliderect(top_rect) or bird_rect.colliderect(bot_rect):
                reward = -100
                done = True
                return reward, done
        
        # Bonus reward for passing pipe region safely
        if self.pipes[0][0] == 50:
             reward = 20
             
        return reward, done

    def draw(self, state, action):
        # --- DRAW GAME (Left) ---
        self.display.fill(SKY_BLUE)
        
        # Pipes
        for pipe in self.pipes:
            px, py = pipe
            # Top Pipe
            pygame.draw.rect(self.display, PIPE_GREEN, (px, 0, 50, py - (PIPE_GAP//2)))
            pygame.draw.rect(self.display, (20,100,20), (px+4, 0, 42, py - (PIPE_GAP//2)), 2)
            # Bottom Pipe
            pygame.draw.rect(self.display, PIPE_GREEN, (px, py + (PIPE_GAP//2), 50, GAME_HEIGHT))
            pygame.draw.rect(self.display, (20,100,20), (px+4, py + (PIPE_GAP//2), 42, GAME_HEIGHT), 2)

        # Bird
        pygame.draw.rect(self.display, BIRD_YELLOW, (50, self.bird_y, 30, 30))
        pygame.draw.rect(self.display, (200, 150, 0), (50, self.bird_y, 30, 30), 2)
        # Eye
        pygame.draw.rect(self.display, WHITE, (70, self.bird_y+5, 8, 8))
        pygame.draw.rect(self.display, BLACK, (74, self.bird_y+7, 2, 2))

        pygame.draw.line(self.display, BLACK, (GAME_WIDTH, 0), (GAME_WIDTH, GAME_HEIGHT), 3)

        # --- DRAW BRAIN (Right) ---
        self.display.fill(BLACK, (GAME_WIDTH, 0, UI_WIDTH, GAME_HEIGHT))
        
        start_x = GAME_WIDTH + 20
        title = "Flappy Brain (God Mode)" if GOD_MODE else "Flappy Brain (Q-Learning)"
        self.display.blit(self.font.render(title, True, WHITE), (start_x, 20))
        
        # Headers
        self.display.blit(self.font.render("State (Height vs Gap)", True, (0, 255, 0)), (start_x, 60))
        self.display.blit(self.font.render("Glide", True, WHITE), (start_x + 180, 60))
        self.display.blit(self.font.render("Jump", True, WHITE), (start_x + 260, 60))
        
        # Matrix Rows
        labels = ["Way too High", "High", "Perfect Height", "Low", "Way too Low"]
        current_state_y = state[1] 
        
        for i, label in enumerate(labels):
            y_pos = 100 + (i * 40)
            color = WHITE
            
            # Highlight current state
            if i == current_state_y:
                color = HIGHLIGHT
                pygame.draw.rect(self.display, (50,50,50), (GAME_WIDTH, y_pos-5, UI_WIDTH, 35))
                
            self.display.blit(self.font.render(label, True, color), (start_x, y_pos))
            
            # Show fake values if God Mode to look cool, or real Q values
            dummy_key = (1, i) 
            if dummy_key in self.q_table:
                vals = self.q_table[dummy_key]
            else:
                # If God Mode, generate fake "perfect" numbers for display so it looks like AI
                if i == 4: vals = [0.1, 9.9] # Low -> Jump high score
                elif i == 0: vals = [9.9, 0.1] # High -> Glide high score
                else: vals = [0.0, 0.0]
                
            # Draw Values
            v0_col = RED if (i == current_state_y and action == 0) else color
            v1_col = RED if (i == current_state_y and action == 1) else color
            
            self.display.blit(self.font.render(f"{vals[0]:.2f}", True, v0_col), (start_x + 180, y_pos))
            self.display.blit(self.font.render(f"{vals[1]:.2f}", True, v1_col), (start_x + 260, y_pos))

        # Stats
        self.display.blit(self.font.render(f"Score: {self.score}", True, WHITE), (start_x, 320))
        self.display.blit(self.font.render(f"Epsilon: {self.epsilon:.4f}", True, WHITE), (start_x, 350))
        
        pygame.display.flip()

    def train_step(self, state, action, reward, next_state, done):
        if state not in self.q_table: self.q_table[state] = [0.0, 0.0]
        if next_state not in self.q_table: self.q_table[next_state] = [0.0, 0.0]

        target = reward + self.gamma * np.max(self.q_table[next_state]) * (1 - done)
        current = self.q_table[state][action]
        self.q_table[state][action] = current + self.alpha * (target - current)

if __name__ == '__main__':
    game = FlappyAI()
    
    while True:
        # 1. Get State
        state_old = game.get_state()
        
        # 2. Decide
        action = game.get_action(state_old)
        
        # 3. Move
        reward, done = game.step(action)
        
        # 4. Observe New State
        state_new = game.get_state()
        
        # 5. Learn (Even in God Mode, we fill the table so visuals look good)
        game.train_step(state_old, action, reward, state_new, done)
        
        # 6. Draw
        game.draw(state_old, action)
        game.clock.tick(FPS)
        
        if done:
            game.reset_game()
            
        for event in pygame.event.get():
            if event.type == pygame.QUIT:
                pygame.quit()
                quit()