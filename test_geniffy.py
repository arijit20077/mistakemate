from dotenv import load_dotenv
from geniffy import Geniffy

load_dotenv()          # reads GENIFFY_API_KEY from your .env file
client = Geniffy()     # connects to Geniffy using the key

# Each student gets their own memory space
mem = client.space("test_student_1")

print("1. Saving a memory...")
source = mem.memories.add(
    "In a fractions question, the student answered 1/2 + 1/3 = 2/5. "
    "Misconception: added the denominators instead of finding a common denominator."
)

print("2. Waiting for Geniffy to learn it (a few seconds)...")
mem.sources.wait(source.id)

print("3. Getting the briefing back from memory:\n")
print(mem.briefing(cue="fractions practice"))

print("\n4. Searching memory for 'denominator':\n")
print(mem.search("denominator", limit=3))

print("\nSUCCESS: Geniffy saved and recalled the memory!")