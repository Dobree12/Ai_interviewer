"""
Main entry point for the Interviewer application.
Terminal-based interface for conducting AI-powered interviews.
"""

import sys
from typing import Optional

from llm import get_llm_provider
from interview import Interview
from storage import InterviewStorage
from analysis import analyze_summary, analyze_interviews_by_topic, summarize_topics


def print_header():
    """Print application header."""
    print("\n" + "=" * 80)
    print(" " * 25 + "AI INTERVIEWER")
    print("=" * 80)
    print("An interactive AI-powered interview system")
    print("=" * 80 + "\n")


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
        if line.strip().upper() == "END":
            break
        if not line.strip() and answer_lines:
            # Empty line after some content means done
            break
        answer_lines.append(line)

    answer = "\n".join(answer_lines).strip()

    if not answer:
        answer = "[No answer provided]"

    return answer


def run_interview():
    """Run a new interview session."""
    provider_name = "ollama"


    topics = [
    "AI in the workplace",
    "Leadership and team culture",
    "Career growth and learning",
]
    # Choose topic
    print("\nSelect interview topic:")
    for i, option in enumerate(topics, 1):
        print(f"{i}. {option}")

    while True:
        topic_choice = input("\nEnter choice [1]: ").strip() or "1"
        if topic_choice.isdigit():
            choice = int(topic_choice)
            if 1 <= choice <= len(topics):
                topic = topics[choice - 1]
                break
            else:
                print("Please enter a number from the list.")
        else:
            print("Please enter a valid number.")

    # Get number of questions
    while True:
        num_questions_input = get_user_input("Number of questions (3-5)", "5")
        try:
            num_questions = int(num_questions_input)
            if 3 <= num_questions <= 5:
                break
            else:
                print("Please enter a number between 3 and 5.")
        except ValueError:
            print("Please enter a valid number.")


    # Initialize LLM provider
    try:
        llm_provider = get_llm_provider(provider_name)
    except Exception as e:
        print(f"\nError initializing LLM provider: {e}")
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

        summary_analysis = analyze_summary(interview.summary)

        # Display summary
        print("\n" + "=" * 80)
        print("INTERVIEW SUMMARY")
        print("=" * 80)
        print(interview.summary)
        print("\nSUMMARY ANALYSIS")
        print(f"Sentiment: {summary_analysis['sentiment_label']} ({summary_analysis['sentiment_score']:.2f})")
        print("=" * 80)

        # Save interview
        storage = InterviewStorage()
        interview_data = interview.get_interview_data()
        interview_data["summary_analysis"] = summary_analysis
        json_path = storage.save_interview(interview_data)
        txt_path = storage.export_to_text(interview_data)

        print("\nInterview saved!")
        print(f"   JSON: {json_path}")
        print(f"   Text: {txt_path}")

    except KeyboardInterrupt:
        print("\n\nInterview interrupted by user.")
        save_partial = input("Save partial interview? (y/N): ").strip().lower()
        if save_partial == "y":
            storage = InterviewStorage()
            json_path = storage.save_interview(interview.get_interview_data())
            print(f"Partial interview saved to: {json_path}")

    except Exception as e:
        print(f"\nError during interview: {e}")
        import traceback

        traceback.print_exc()


def view_saved_interviews():
    """View list of saved interviews."""
    storage = InterviewStorage()
    interviews = storage.list_interviews()

    if not interviews:
        print("\nNo saved interviews found.")
        return

    print("\n" + "=" * 80)
    print("SAVED INTERVIEWS")
    print("=" * 80)

    for i, interview in enumerate(interviews, 1):
        print(f"\n{i}. {interview['topic']}")
        print(f"   Date: {interview['timestamp']}")
        print(f"   Questions: {interview['num_questions']}")
        print(f"   File: {interview['filename']}")

    print("\n" + "=" * 80)

    # Option to view a specific interview
    choice = input("\nEnter interview number to view details (or press Enter to go back): ").strip()
    if choice.isdigit():
        idx = int(choice) - 1
        if 0 <= idx < len(interviews):
            view_interview_details(interviews[idx])


def view_interview_details(interview_info: dict):
    """View details of a specific interview."""
    storage = InterviewStorage()
    data = storage.load_interview(interview_info["filepath"])

    print("\n" + "=" * 80)
    print(f"INTERVIEW: {data['topic']}")
    print("=" * 80)
    print(f"Date: {data['timestamp']}\n")

    for i, qa in enumerate(data.get("qa_pairs", []), 1):
        print(f"Question {i}:")
        print(f"  {qa['question']}")
        print(f"\nAnswer {i}:")
        print(f"  {qa['answer']}")
        print("-" * 80)

    if data.get("summary"):
        print(data["summary"])
    if data.get("summary_analysis"):
        analysis = data["summary_analysis"]
        print("\nSUMMARY ANALYSIS:")
        print(f"  Sentiment: {analysis.get('sentiment_label', 'neutral')} ({analysis.get('sentiment_score', 0.0):.2f})")

    print("=" * 80)


def main():
    """Main application loop."""
    print_header()

    while True:
        print("\nMain Menu:")
        print("1. Start new interview")
        print("2. View saved interviews")
        print("3. Analyze all summaries")
        print("4. Exit")

        choice = input("\nEnter choice [1]: ").strip() or "1"

        if choice == "1":
            run_interview()
        elif choice == "2":
            view_saved_interviews()
        elif choice == "3":
            storage = InterviewStorage()
            interviews = storage.list_interviews()
            interview_data = []
            for item in interviews:
                data = storage.load_interview(item["filepath"])
                if data.get("completed"):
                    interview_data.append(data)

            topic_results = analyze_interviews_by_topic(interview_data)
            topic_summaries = summarize_topics(interview_data)
            print("\nANALYSIS OF ALL INTERVIEWS (BY TOPIC)")
            print("\nBased on the completed interviews, the overall themes are:\n")

            for topic in [
                "AI in the workplace",
                "Leadership and team culture",
                "Career growth and learning",
            ]:
                summary_data = topic_summaries.get(topic, {})
                summary_text = summary_data.get("summary", "No summary available.")
                print(f"{topic}: {summary_text}\n")

            for topic in [
                "AI in the workplace",
                "Career growth and learning",
                "Leadership and team culture",
            ]:
                data = topic_results.get(topic)
                print("\n" + "=" * 80)
                print(f"TOPIC: {topic}")
                print("=" * 80)
                if not data or data["total"] == 0:
                    print("No interviews found for this topic.")
                    continue

                print(
                    f"Users are mostly {data['top_feeling']} about {topic.lower()}."
                )

                print("\nPercentage of feelings:")
                for feeling, pct in sorted(
                    data["feelings_percent"].items(),
                    key=lambda item: item[1],
                    reverse=True,
                ):
                    print(f"{pct}% were {feeling}")

                summary_meta = topic_summaries.get(topic, {})
                if summary_meta.get("insufficient", 0) > 0:
                    print(
                        f"\nNote: {summary_meta['insufficient']} interview(s) had insufficient answers and were excluded."
                    )
        elif choice == "4":
            print("\nGoodbye!")
            break
        else:
            print("Invalid choice. Please try again.")


if __name__ == "__main__":
    try:
        main()
    except KeyboardInterrupt:
        print("\n\nGoodbye!")
        sys.exit(0)
