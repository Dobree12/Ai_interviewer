"""
Main entry point for the Interviewer application.
Terminal-based interface for conducting AI-powered interviews.
"""

import sys
from llm import get_llm_provider
from interview import Interview
from storage import InterviewStorage


def print_header():
    """Print application header."""
    print("\n" + "="*80)
    print(" " * 25 + "AI INTERVIEWER")
    print("="*80)
    print("An interactive AI-powered interview system")
    print("="*80 + "\n")


def get_user_input(prompt: str, default: Optional[str] = None) -> str:
    """Get user input with optional default value."""
    if default:
        full_prompt = f"{prompt} [{default}]: "
    else:
        full_prompt = f"{prompt}: "
    
    response = input(full_prompt).strip()
    return response if response else (default or "")


def collect_answer(question: str, question_num: int) -> str:
    """Collect answer from user for a given question."""
    print(f"\n{question}")
    print("-" * 80)
    
    answer_lines = []
    print("Enter your answer (press Enter twice or type 'END' on a new line to finish):")
    
    while True:
        line = input()
        if line.strip().upper() == 'END':
            break
        if not line.strip() and answer_lines:
            # Empty line after some content means done
            break
        answer_lines.append(line)
    
    answer = '\n'.join(answer_lines).strip()
    
    if not answer:
        answer = "[No answer provided]"
    
    return answer


def run_interview():
    """Run a new interview session."""
    provider_name = "ollama"

    # Get topic
    topic = get_user_input("\nEnter interview topic", "AI in the workplace")
    if not topic:
        print("É?O Topic cannot be empty. Exiting.")
        return

    # Get number of questions
    num_questions_input = get_user_input("Number of questions (3-5)", "5")
    try:
        num_questions = int(num_questions_input)
        num_questions = max(3, min(5, num_questions))
    except ValueError:
        num_questions = 5
        print(f"Ésˇã,?  Invalid input, using default: {num_questions}")

    # Initialize LLM provider
    try:
        llm_provider = get_llm_provider(provider_name)
    except Exception as e:
        print(f"\nÉ?O Error initializing LLM provider: {e}")
        return

    # Create interview
    interview = Interview(llm_provider, topic, num_questions)

    try:
        # Generate questions
        interview.generate_questions()

        # Conduct interview
        interview.conduct_interview(collect_answer)

        # Generate summary
        interview.generate_summary()
        interview.complete()

        # Display summary
        print("\n" + "="*80)
        print("INTERVIEW SUMMARY")
        print("="*80)
        print(interview.summary)
        print("="*80)

        # Save interview
        storage = InterviewStorage()
        json_path = storage.save_interview(interview.get_interview_data())
        txt_path = storage.export_to_text(interview.get_interview_data())

        print(f"\nÉo. Interview saved!")
        print(f"   JSON: {json_path}")
        print(f"   Text: {txt_path}")

    except KeyboardInterrupt:
        print("\n\nÉsˇã,?  Interview interrupted by user.")
        save_partial = input("Save partial interview? (y/N): ").strip().lower()
        if save_partial == 'y':
            storage = InterviewStorage()
            json_path = storage.save_interview(interview.get_interview_data())
            print(f"Éo. Partial interview saved to: {json_path}")

    except Exception as e:
        print(f"\nÉ?O Error during interview: {e}")
        import traceback
        traceback.print_exc()


def view_saved_interviews():
    """View list of saved interviews."""
    storage = InterviewStorage()
    interviews = storage.list_interviews()
    
    if not interviews:
        print("\nüìÅ No saved interviews found.")
        return
    
    print("\n" + "="*80)
    print("SAVED INTERVIEWS")
    print("="*80)
    
    for i, interview in enumerate(interviews, 1):
        print(f"\n{i}. {interview['topic']}")
        print(f"   Date: {interview['timestamp']}")
        print(f"   Questions: {interview['num_questions']}")
        print(f"   File: {interview['filename']}")
    
    print("\n" + "="*80)
    
    # Option to view a specific interview
    choice = input("\nEnter interview number to view details (or press Enter to go back): ").strip()
    if choice.isdigit():
        idx = int(choice) - 1
        if 0 <= idx < len(interviews):
            view_interview_details(interviews[idx])


def view_interview_details(interview_info: dict):
    """View details of a specific interview."""
    storage = InterviewStorage()
    data = storage.load_interview(interview_info['filepath'])
    
    print("\n" + "="*80)
    print(f"INTERVIEW: {data['topic']}")
    print("="*80)
    print(f"Date: {data['timestamp']}\n")
    
    for i, qa in enumerate(data.get('qa_pairs', []), 1):
        print(f"Question {i}:")
        print(f"  {qa['question']}")
        print(f"\nAnswer {i}:")
        print(f"  {qa['answer']}")
        print("-" * 80)
    
    if data.get('summary'):
        print("\nSUMMARY:")
        print(data['summary'])
    
    print("="*80)


def main():
    """Main application loop."""
    print_header()
    
    while True:
        print("\nMain Menu:")
        print("1. Start new interview")
        print("2. View saved interviews")
        print("3. Exit")
        
        choice = input("\nEnter choice [1]: ").strip() or "1"
        
        if choice == "1":
            run_interview()
        elif choice == "2":
            view_saved_interviews()
        elif choice == "3":
            print("\nüëã Goodbye!")
            break
        else:
            print("‚ùå Invalid choice. Please try again.")


if __name__ == "__main__":
    try:
        main()
    except KeyboardInterrupt:
        print("\n\nüëã Goodbye!")
        sys.exit(0)


