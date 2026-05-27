# ====================================================================
# Guessmaker Bot using JSON Data (Ultra-Robust & Reliable)
# ====================================================================

import os
import sys
import math
import warnings
import time
import contextlib
import random

# Suppress standard warnings
warnings.filterwarnings("ignore")

# Load the test questions dataset
try:
    from test_questions import TEST_TARGETS
except ImportError:
    print("Error: Could not import TEST_TARGETS from test_questions.py")
    TEST_TARGETS = {}

def get_next_question(history, score):
    """
    Determine the next action (question) based ONLY on the 
    predefined questions in TEST_TARGETS.
    """
    asked_questions = [q for q, a in history]
    
    # If no questions asked, start with the core hierarchy (now handled later)
    pass

    # Core Question Dictionaries
    core_male_qs = ["is this person male?", "are they male?", "is he male?"]
    core_female_qs = ["is this person female?", "are they female?", "is she female?"]
    core_alive_qs = ["is he alive?", "is she alive?", "are they alive?", "is the person alive?"]
    core_dead_qs = ["are they deceased?", "is he deceased?", "is she deceased?", "is the person deceased?"]
    
    def randomize_core_question(q):
        q_low = q.lower()
        if q_low in core_male_qs or q_low in core_female_qs:
            return random.choice(["Are they male?", "Are they female?"])
        if q_low in core_alive_qs or q_low in core_dead_qs:
            return random.choice(["Are they alive?", "Are they deceased?"])
        return q

    # Build sets of all profession and country questions
    all_profession_qs = set()
    all_country_qs = set()
    for d in TEST_TARGETS.values():
        qs = d.get("questions", [])
        if len(qs) >= 4:
            all_profession_qs.add(qs[2])
            all_country_qs.add(qs[3])

    # Extract semantic knowledge from history to avoid asking opposites/synonyms
    known_gender = None
    known_alive = None
    known_profession_q = None
    known_country_q = None
    rejected_targets = set()
    
    for q, a in history:
        q_low = q.lower()
        if q_low in core_male_qs:
            if a in ["Yes", "Probably"]: known_gender = "Male"
            elif a in ["No", "Probably not"]: known_gender = "Female"
        elif q_low in core_female_qs:
            if a in ["Yes", "Probably"]: known_gender = "Female"
            elif a in ["No", "Probably not"]: known_gender = "Male"
        elif q_low in core_alive_qs:
            if a in ["Yes", "Probably"]: known_alive = True
            elif a in ["No", "Probably not"]: known_alive = False
        elif q_low in core_dead_qs:
            if a in ["Yes", "Probably"]: known_alive = False
            elif a in ["No", "Probably not"]: known_alive = True
            
        if q in all_profession_qs and a in ["Yes", "Probably"]:
            known_profession_q = q
        if q in all_country_qs and a in ["Yes", "Probably"]:
            known_country_q = q
            
        if q.startswith("MY GUESS:"):
            guessed_name = q.replace("MY GUESS: Are you thinking of ", "").replace("?", "").strip().lower()
            if a in ["No", "Probably not"]:
                rejected_targets.add(guessed_name)

    # Filter possible targets based on history
    possible_targets = []
    for name, data in TEST_TARGETS.items():
        consistent = True
        for q, a in history:
            q_low = q.lower()
            is_match = False
            
            if q.startswith("MY GUESS:"):
                guessed_name = q.replace("MY GUESS: Are you thinking of ", "").replace("?", "").strip()
                is_match = (name.lower() == guessed_name.lower())
            elif "are they a person" in q_low or "is it a person" in q_low:
                is_match = (data.get("category") == "People")
            elif q_low in core_male_qs:
                is_match = (data.get("gender") == "Male")
            elif q_low in core_female_qs:
                is_match = (data.get("gender") == "Female")
            elif q_low in core_alive_qs:
                is_match = any("alive" in cq.lower() for cq in data.get("questions", []))
            elif q_low in core_dead_qs:
                is_match = any("die" in cq.lower() or "death" in cq.lower() or "deceased" in cq.lower() for cq in data.get("questions", []))
            else:
                # General question match
                is_match = (q in data.get("questions", []))
            
            # Check consistency
            if a in ["Yes", "Probably"] and not is_match:
                consistent = False
                break
            if a in ["No", "Probably not"] and is_match:
                consistent = False
                break
                
        if consistent:
            possible_targets.append((name, data))

    # 1. If only one target remains, make a guess
    if len(possible_targets) == 1:
        name = possible_targets[0][0]
        guess = f"MY GUESS: Are you thinking of {name}?"
        if guess not in asked_questions:
            return guess



    # 2. If no targets remain, the user might have thought of something outside the dataset
    # or answered inconsistently. Fallback to any unasked question from the entire pool,
    # but strictly respect the known semantic state!
    if not possible_targets:
        fallback_targets = [d for name, d in TEST_TARGETS.items() if name.lower() not in rejected_targets]
        
        # Soft-strict filtering: apply filters only if they don't empty the pool
        if known_gender is not None:
            g_filtered = [d for d in fallback_targets if d.get("gender") == known_gender]
            if g_filtered: fallback_targets = g_filtered
            
        if known_profession_q:
            p_filtered = [d for d in fallback_targets if known_profession_q in d.get("questions", [])]
            if p_filtered: fallback_targets = p_filtered
            
        if known_country_q:
            c_filtered = [d for d in fallback_targets if known_country_q in d.get("questions", [])]
            if c_filtered: fallback_targets = c_filtered
            
        all_pool = []
        for d in fallback_targets:
            all_pool.extend(d.get("questions", []))
            
        remaining_pool = list(set(all_pool) - set(asked_questions))
        
        if known_alive is True:
            death_words = [" die", " death", " deceased", " suicide", " passed away", " grave", " buried", " assassinated", " overdose", " funeral", " accident", " murder", " killed", " fatal"]
            filtered_pool = []
            for q in remaining_pool:
                q_low = q.lower()
                if any(w in q_low for w in death_words) and "'" not in q_low and '"' not in q_low:
                    continue
                filtered_pool.append(q)
            remaining_pool = filtered_pool
            
        if remaining_pool:
            return randomize_core_question(random.choice(remaining_pool))
        return "Is it someone who is globally famous?"

    # ENFORCE HIERARCHY: Gender -> Living Status -> Profession -> Country
    if known_gender is None:
        return randomize_core_question("Is this person male?")
    
    if known_alive is None:
        return randomize_core_question("Is he alive?")
        
    profession_known = bool(known_profession_q)
    country_known = bool(known_country_q)

    if possible_targets:
        prof_set = set()
        country_set = set()
        for name, data in possible_targets:
            qs = data.get("questions", [])
            if len(qs) >= 4:
                prof_set.add(qs[2])
                country_set.add(qs[3])
        if len(prof_set) <= 1:
            profession_known = True
        if len(country_set) <= 1:
            country_known = True

    # 3. Smart Selection: Pick a question that splits the remaining targets most evenly (Entropy-based)
    question_stats = {}
    for name, data in possible_targets:
        # Include category/gender as virtual questions if not already asked
        virtual_qs = []
        if "Are they a person?" not in asked_questions: virtual_qs.append("Are they a person?")
        if "Is this person male?" not in asked_questions and data.get("category") == "People": 
            virtual_qs.append("Is this person male?")
        
        target_qs = set(data.get("questions", [])) | set(virtual_qs)
        for q in target_qs:
            if q not in asked_questions:
                question_stats[q] = question_stats.get(q, 0) + 1
    
    target_count = len(possible_targets)
    best_q = None
    best_score = float('inf') # We want to minimize the difference from the 50/50 split
    redundant_questions = set()
    
    for q, count in question_stats.items():
        q_low = q.lower()
        
        # If a question is present in ALL remaining targets, or NONE, it provides 0 information
        if count == target_count or count == 0:
            redundant_questions.add(q)
            continue
            
        # Semantic redundancy: don't ask about gender/status if already known
        if known_gender is not None and (q_low in core_male_qs or q_low in core_female_qs):
            redundant_questions.add(q)
            continue
        if known_alive is not None and (q_low in core_alive_qs or q_low in core_dead_qs):
            redundant_questions.add(q)
            continue
            
        if known_alive is True:
            death_words = [" die", " death", " deceased", " suicide", " passed away", " grave", " buried", " assassinated", " overdose", " funeral", " accident", " murder", " killed", " fatal"]
            if any(w in q_low for w in death_words) and "'" not in q_low and '"' not in q_low:
                redundant_questions.add(q)
                continue
            
    # Force profession or country questions if not yet established
    if not profession_known:
        prof_stats = {q: c for q, c in question_stats.items() if q in all_profession_qs}
        if prof_stats:
            question_stats = prof_stats
    elif not country_known:
        country_stats = {q: c for q, c in question_stats.items() if q in all_country_qs}
        if country_stats:
            question_stats = country_stats
            
    for q, count in question_stats.items():
        if q in redundant_questions:
            continue
            
        # Score is the distance from 50% split
        split_score = abs(count - (target_count / 2))
        if split_score < best_score:
            best_score = split_score
            best_q = q
        elif split_score == best_score:
            # Tie-breaker: prefer shorter questions or just random
            if best_q and len(q) < len(best_q):
                best_q = q

    if best_q:
        return randomize_core_question(best_q)

    # 4. Final Fallback: Pick any unasked, non-redundant question from the possible targets
    pool = []
    for name, data in possible_targets:
        pool.extend(data.get("questions", []))
    pool = list(set(pool) - set(asked_questions) - redundant_questions)
    if pool:
        return randomize_core_question(random.choice(pool))
        
    # 5. If we have multiple targets but no questions to split them, just start guessing them
    if possible_targets:
        for name, data in possible_targets:
            guess = f"MY GUESS: Are you thinking of {name}?"
            if guess not in asked_questions:
                return guess

    return "Is it something I should know?"

def main():
    print("=====================================================")
    print("              THE GREAT GUESSMAKER BOT                 ")
    print("=====================================================")
    print("I am Guessmaker! I can guess what you are thinking.")
    print("Think of a concept/theory, person, thing, show/movie/book,")
    print("place, living being, or a body part (real or imaginary)!")
    print("\n[Mode: JSON Data Challenge (111 Questions)]")
    print("\nAnswer options:")
    print(" y  - Yes")
    print(" n  - No")
    print(" d  - Don't know")
    print(" p  - Probably")
    print(" pn - Probably not")
    print("\nType 'q' or 'quit' to exit.")
    print("=====================================================\n")
    
    # State initialization
    score = 1
    history = []
    max_questions = 111
    
    for step in range(1, max_questions + 1):
        question = get_next_question(history, score)
        
        print(f"\n[Question {step} | Score: {score}]")
        print(f"Guessmaker: {question}")
        
        while True:
            try:
                answer = input("You (y/n/d/p/pn): ").strip().lower()
            except EOFError:
                return
                
            if answer in ['y', 'yes']:
                score = round(score * 5, 3)
                ans_text = "Yes"
                is_yes = True
                break
            elif answer in ['n', 'no']:
                score = round(score / 5, 3)
                ans_text = "No"
                is_yes = False
                break
            elif answer in ['d', 'dont know', "don't know"]:
                ans_text = "Don't know"
                is_yes = False
                break
            elif answer in ['p', 'probably']:
                score = round(score + math.sqrt(abs(score)), 3)
                ans_text = "Probably"
                is_yes = True # Treat as Yes for filtering
                break
            elif answer in ['pn', 'probably not']:
                score = round(score - math.sqrt(abs(score)), 3)
                ans_text = "Probably not"
                is_yes = False # Treat as No for filtering
                break
            elif answer in ['quit', 'exit', 'q']:
                print("\nGuessmaker: Ah, giving up so soon? Farewell!")
                return
            else:
                print("Invalid input. Please answer y, n, d, p, or pn.")
                
        history.append((question, ans_text))
        
        if question.startswith("MY GUESS:") and is_yes:
            # Plus square of the number of current questions for every right guess
            score = round(score + (step ** 2), 3)
            print(f"\n*** Guessmaker: I guessed it right! I am unstoppable! ***")
            print(f"Total Questions Asked: {step}")
            print(f"Final Score: {score}")
            return
        elif question.startswith("MY GUESS:") and not is_yes:
            # Minus square root of the number of current questions for every wrong guess
            score = round(score - math.sqrt(step), 3)
            print(f"\nGuessmaker: Hmm... my mistake. Let me think deeper... (Score penalty applied! New Score: {score})")

    print("\n*** Guessmaker: I have asked 111 questions and am stumped. You have defeated me! ***")
    print(f"Final Score: {score}")

if __name__ == "__main__":
    while True:
        try:
            main()
            choice = input("\nPlay again? (y/n): ").strip().lower()
            if choice != 'y':
                break
        except KeyboardInterrupt:
            print("\n\nGame interrupted. Farewell!")
            break
        except Exception as e:
            import traceback
            traceback.print_exc()
            break
