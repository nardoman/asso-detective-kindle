ACEDET.addPackText({"format": 1, "pack": "story2", "lang": "en", "name": "Test story",
 "stories": {"s2": {"title": "The Two Keys", "blurb": "A tiny two-episode test story."}},
 "cases": {
 "a": {
  "title": "The First Key", "blurb": "Episode one of the test story.",
  "chars": {"ace": "Ace", "judge": "Judge"},
  "evidence": {"key": {"name": "Key", "desc": "A small brass key."}},
  "lines": {
   "a_1": "I found a key in my pocket. It is not mine.",
   "a_2": "Case closed. Keep the key, counsel.",
   "wrong_1": "That is not it.",
   "go_1": "Guilty!"
  }
 },
 "b": {
  "title": "The Second Key", "blurb": "Episode two: the key is back.",
  "chars": {"ace": "Ace", "student": "Rufus", "judge": "Judge"},
  "evidence": {"key": {"name": "Key", "desc": "A small brass key."}},
  "locations": {"lab": "Lab"},
  "topics": {"lab.chat": "Small talk", "lab.met": "Last time"},
  "labels": {"done": "Wrap it up"},
  "lines": {
   "b_1": "The lab. I still have that key.",
   "chat_1": "Nice weather for a lab.",
   "met_1": "We met before, counsel!",
   "student_key": "A key? For me?",
   "student_default": "No idea.",
   "judge_key": "Keep your keys to yourself.",
   "judge_default": "Zzz.",
   "end_1": "Done.",
   "wrong_1": "That is not it.",
   "go_1": "Guilty!"
  }
 }
}});
