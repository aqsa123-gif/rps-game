import random as r
import json
import os

def get_computer_choice(user_choice, difficulty):
    """
    Returns computer's choice based on difficulty level
    Easy: More likely to lose
    Medium: Random choice
    Hard: More likely to win
    """
    choices = ["rock", "paper", "scissors"]
    
    if difficulty == "easy":
        # Easy: 70% chance to lose, 20% tie, 10% win
        rand = r.random()
        if rand < 0.7:  # 70% chance - pick losing choice
            if user_choice == "rock":
                return "scissors"  # scissors loses to rock
            elif user_choice == "paper":
                return "rock"      # rock loses to paper
            else:  # scissors
                return "paper"     # paper loses to scissors
        elif rand < 0.9:  # 20% chance - pick same (tie)
            return user_choice
        else:  # 10% chance - pick winning choice
            if user_choice == "rock":
                return "paper"     # paper beats rock
            elif user_choice == "paper":
                return "scissors"  # scissors beats paper
            else:  # scissors
                return "rock"      # rock beats scissors
    
    elif difficulty == "hard":
        # Hard: 70% chance to win, 20% tie, 10% lose
        rand = r.random()
        if rand < 0.7:  # 70% chance - pick winning choice
            if user_choice == "rock":
                return "paper"     # paper beats rock
            elif user_choice == "paper":
                return "scissors"  # scissors beats paper
            else:  # scissors
                return "rock"      # rock beats scissors
        elif rand < 0.9:  # 20% chance - pick same (tie)
            return user_choice
        else:  # 10% chance - pick losing choice
            if user_choice == "rock":
                return "scissors"  # scissors loses to rock
            elif user_choice == "paper":
                return "rock"      # rock loses to paper
            else:  # scissors
                return "paper"     # paper loses to scissors
    
    else:  # medium - completely random
        return r.choice(choices)

emojis = {
    "rock": "🪨",
    "paper": "📄",
    "scissors": "✂️"
}

# File to store high scores
SCORES_FILE = "rps_scores.json"

def load_scores():
    """Load high score and best streak from file"""
    if os.path.exists(SCORES_FILE):
        try:
            with open(SCORES_FILE, 'r') as f:
                data = json.load(f)
                return data.get('high_score', 0), data.get('best_streak', 0)
        except:
            return 0, 0
    return 0, 0

def save_scores(high_score, best_streak):
    """Save high score and best streak to file"""
    data = {
        'high_score': high_score,
        'best_streak': best_streak
    }
    with open(SCORES_FILE, 'w') as f:
        json.dump(data, f)

# Main game loop - allows replaying
choices = ["rock", "paper", "scissors"]

# Load saved scores
high_score, best_streak = load_scores()

print("Welcome to Rock Paper Scissors!")
print(f"🏆 High Score: {high_score} wins | 🔥 Best Streak: {best_streak} consecutive wins\n")

while True:  # Outer loop for replaying
    # Reset game variables for new game
    won = False
    tries = 0
    wins = 0
    losses = 0
    ties = 0
    current_streak = 0  # Track consecutive wins in current game
    
    # Ask for difficulty level
    while True:
        difficulty = input("Choose difficulty (easy/medium/hard): ").lower()
        if difficulty in ["easy", "medium", "hard"]:
            print(f"You selected {difficulty} difficulty. Good luck!\n")
            break
        else:
            print("Invalid choice! Please enter 'easy', 'medium', or 'hard'.")
    
    # Game loop
    while not won:
        user_choice = input("Choose rock, paper, or scissors (or 'quit' to exit): ").lower()
        
        if user_choice == "quit" or user_choice == "q":
            print(f"\nYou quit after {tries} tries. Thanks for playing!")
            print(f"Final Statistics:")
            print(f"Wins: {wins}, Losses: {losses}, Ties: {ties}")
            # Update high score if current wins is higher
            if wins > high_score:
                high_score = wins
                print(f"🏆 New high score: {high_score} wins!")
            # Update best streak if current streak is higher
            if current_streak > best_streak:
                best_streak = current_streak
                print(f"🔥 New best streak: {best_streak} consecutive wins!")
            print(f"\n📊 Overall Records:")
            print(f"High Score: {high_score} wins")
            print(f"Best Streak: {best_streak} consecutive wins")
            save_scores(high_score, best_streak)
            break
        
        if user_choice not in choices:
            print("Invalid choice! Please choose rock, paper, or scissors.")
            continue
        
        tries += 1
        computer_choice = get_computer_choice(user_choice, difficulty)
        print(f"Computer chose: {computer_choice}")
        print(f"Try #{tries}")
        
        if user_choice == computer_choice:
            print("It is a tie! 🤝")
            ties += 1
        elif (user_choice == "rock" and computer_choice == "scissors") or\
            (user_choice == "paper" and computer_choice == "rock") or\
            (user_choice == "scissors" and computer_choice == "paper"):
            print("you win! 🎉")
            wins += 1
            current_streak += 1
            # Update best streak if current streak is higher
            if current_streak > best_streak:
                best_streak = current_streak
                print(f"🔥 New best streak: {best_streak}!")
            won = True
        else:
            print("you lose! 😔")
            losses += 1
            current_streak = 0  # Reset streak on loss
        
        print(f"Current Stats - Wins: {wins}, Losses: {losses}, Ties: {ties}\n")
    
    if won:
        # Update high score if current wins is higher
        if wins > high_score:
            high_score = wins
            print(f"\n🏆 NEW HIGH SCORE: {high_score} wins! 🏆")
        
        print("\n" + "="*50)
        print("🏆 YOU ARE A CHAMPION! 🏆")
        print("="*50)
        print(f"\nCongratulations! You won in {tries} tries!")
        print(f"Final Statistics:")
        print(f"Wins: {wins}, Losses: {losses}, Ties: {ties}")
        print(f"Current Streak: {current_streak} consecutive wins")
        print(f"\n📊 Overall Records:")
        print(f"High Score: {high_score} wins")
        print(f"Best Streak: {best_streak} consecutive wins")
        
        # Save scores after each game
        save_scores(high_score, best_streak)
    
    # Ask if player wants to play again
    while True:
        play_again = input("\nDo you want to play again? (yes/no): ").lower()
        if play_again in ["yes", "y", "no", "n"]:
            break
        else:
            print("Invalid choice! Please enter 'yes' or 'no'.")
    
    if play_again in ["no", "n"]:
        print("Thanks for playing! Goodbye!")
        break
    else:
        print("\n" + "="*50 + "\n")  # Visual separator between games