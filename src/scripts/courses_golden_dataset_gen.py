#!/usr/bin/env python3
"""
Generate a golden dataset of query-answer pairs for the courses catalog.
Query: User search intent (what type of course they're looking for)
Answer: List of matching courses (title, author, duration, difficulty)
"""

import csv

# Canonical course list - matches courses.csv structure
# (title, author, keywords, difficulties, duration_range, topics)
COURSES = [
    ("Python for Data Science", "Sarah Chen", ["python", "data science", "pandas", "numpy", "data analysis", "machine learning"], ["Beginner", "Intermediate"], "4-8 weeks", ["data", "python"]),
    ("React & TypeScript Mastery", "Marcus Johnson", ["react", "typescript", "frontend", "web", "javascript"], ["Intermediate", "Advanced"], "6-12 weeks", ["web", "frontend"]),
    ("AWS Solutions Architect", "Elena Rodriguez", ["aws", "cloud", "amazon", "infrastructure"], ["Intermediate", "Advanced"], "8-16 weeks", ["cloud", "devops"]),
    ("Machine Learning with Scikit-Learn", "David Kim", ["machine learning", "ml", "scikit-learn", "python", "data science"], ["Intermediate", "Advanced"], "5-10 weeks", ["data", "ml", "python"]),
    ("Docker & Kubernetes", "Priya Sharma", ["docker", "kubernetes", "containers", "devops"], ["Intermediate", "Advanced"], "4-8 weeks", ["devops", "cloud"]),
    ("SQL for Data Analysts", "James Wilson", ["sql", "database", "data", "analytics"], ["Beginner", "Intermediate"], "2-4 weeks", ["data"]),
    ("Rust Systems Programming", "Anna Kowalski", ["rust", "systems", "performance"], ["Intermediate", "Advanced"], "6-10 weeks", ["systems"]),
    ("GraphQL APIs with Node.js", "Omar Hassan", ["graphql", "node", "nodejs", "api", "backend"], ["Intermediate"], "3-5 weeks", ["web", "backend"]),
    ("Introduction to Git & GitHub", "Lisa Park", ["git", "github", "version control"], ["Beginner"], "1-2 weeks", ["tools"]),
    ("Go: Building Cloud Services", "Thomas Mueller", ["go", "golang", "backend", "cloud", "api"], ["Intermediate", "Advanced"], "5-8 weeks", ["backend", "cloud"]),
    ("Cybersecurity Fundamentals", "Yuki Tanaka", ["security", "cybersecurity", "owasp"], ["Beginner", "Intermediate"], "4-6 weeks", ["security"]),
    ("SwiftUI for iOS Development", "Rachel Green", ["swift", "swiftui", "ios", "mobile", "apple"], ["Beginner", "Intermediate"], "6-10 weeks", ["mobile"]),
    ("FastAPI: Modern Python Web APIs", "Carlos Mendez", ["fastapi", "python", "api", "backend"], ["Intermediate"], "2-4 weeks", ["backend", "python"]),
    ("C++ for Game Development", "Nina Petrov", ["c++", "cpp", "game", "games", "gaming"], ["Advanced"], "10-16 weeks", ["systems", "gaming"]),
    ("JavaScript: From Zero to Hero", "Alex Turner", ["javascript", "js", "web", "frontend", "beginner"], ["Beginner"], "4-8 weeks", ["web", "frontend"]),
    ("Terraform for Infrastructure as Code", "Sofia Andersson", ["terraform", "iac", "infrastructure", "cloud", "devops"], ["Intermediate", "Advanced"], "4-6 weeks", ["devops", "cloud"]),
]


def course_matches_query(course, query_lower, difficulty_filter=None, duration_filter=None):
    """Check if a course matches the user query."""
    title, author, keywords, difficulties, duration_range, topics = course
    title_lower = title.lower()
    author_lower = author.lower()
    
    # Keyword match in title, author, or keywords
    query_terms = query_lower.split()
    matches = False
    
    for term in query_terms:
        if len(term) < 3:  # Skip very short words
            continue
        if (term in title_lower or 
            term in author_lower or 
            any(term in k for k in keywords) or
            any(term in t for t in topics)):
            matches = True
            break
    
    # Also check for multi-word phrases
    if not matches and query_lower in " ".join(keywords + topics).lower():
        matches = True
    
    if not matches:
        return False
    
    # Apply optional filters
    if difficulty_filter and difficulty_filter not in difficulties:
        return False
    if duration_filter and duration_filter not in duration_range:
        return False
    
    return True


def format_course_list(courses):
    """Format matching courses as a readable list."""
    lines = []
    for i, (title, author, _, difficulties, duration_range, _) in enumerate(courses, 1):
        diff = ", ".join(difficulties) if isinstance(difficulties, (list, tuple)) else difficulties
        lines.append(f"{i}. {title} by {author} | Duration: {duration_range} | Difficulty: {diff}")
    return "\n".join(lines) if lines else "No matching courses found."


# Golden dataset: (query, expected_matching_course_titles)
# Each query maps to courses that should be returned
GOLDEN_QUERIES = [
    # Technology-specific
    ("I want to learn Python for data analysis", ["Python for Data Science", "Machine Learning with Scikit-Learn", "SQL for Data Analysts"]),
    ("Looking for Python courses", ["Python for Data Science", "Machine Learning with Scikit-Learn", "FastAPI: Modern Python Web APIs"]),
    ("React or frontend development course", ["React & TypeScript Mastery", "JavaScript: From Zero to Hero"]),
    ("I need to learn React and TypeScript", ["React & TypeScript Mastery"]),
    ("AWS or cloud certification", ["AWS Solutions Architect", "Docker & Kubernetes", "Terraform for Infrastructure as Code", "Go: Building Cloud Services"]),
    ("Machine learning course", ["Machine Learning with Scikit-Learn", "Python for Data Science"]),
    ("Docker and Kubernetes training", ["Docker & Kubernetes"]),
    ("SQL for data analysis", ["SQL for Data Analysts", "Python for Data Science"]),
    ("Rust programming course", ["Rust Systems Programming"]),
    ("GraphQL or Node.js API development", ["GraphQL APIs with Node.js"]),
    ("Git and version control basics", ["Introduction to Git & GitHub"]),
    ("Go or Golang backend", ["Go: Building Cloud Services"]),
    ("Cybersecurity for developers", ["Cybersecurity Fundamentals"]),
    ("iOS app development with Swift", ["SwiftUI for iOS Development"]),
    ("FastAPI Python API", ["FastAPI: Modern Python Web APIs"]),
    ("C++ game development", ["C++ for Game Development"]),
    ("JavaScript for beginners", ["JavaScript: From Zero to Hero"]),
    ("Terraform infrastructure", ["Terraform for Infrastructure as Code"]),
    
    # Difficulty-based
    ("Beginner friendly programming courses", ["Introduction to Git & GitHub", "JavaScript: From Zero to Hero", "SQL for Data Analysts", "Python for Data Science", "Cybersecurity Fundamentals", "SwiftUI for iOS Development"]),
    ("Advanced level courses", ["React & TypeScript Mastery", "AWS Solutions Architect", "Machine Learning with Scikit-Learn", "Docker & Kubernetes", "Rust Systems Programming", "Go: Building Cloud Services", "C++ for Game Development", "Terraform for Infrastructure as Code"]),
    ("Intermediate web development", ["React & TypeScript Mastery", "GraphQL APIs with Node.js", "FastAPI: Modern Python Web APIs"]),
    
    # Domain-based
    ("Data science and analytics courses", ["Python for Data Science", "Machine Learning with Scikit-Learn", "SQL for Data Analysts"]),
    ("Cloud and DevOps courses", ["AWS Solutions Architect", "Docker & Kubernetes", "Terraform for Infrastructure as Code", "Go: Building Cloud Services"]),
    ("Web development courses", ["React & TypeScript Mastery", "JavaScript: From Zero to Hero", "GraphQL APIs with Node.js", "FastAPI: Modern Python Web APIs"]),
    ("Backend API development", ["GraphQL APIs with Node.js", "FastAPI: Modern Python Web APIs", "Go: Building Cloud Services"]),
    ("Mobile app development", ["SwiftUI for iOS Development"]),
    ("Security courses", ["Cybersecurity Fundamentals"]),
    
    # Duration-based (implied)
    ("Quick short courses under 4 weeks", ["SQL for Data Analysts", "Introduction to Git & GitHub", "FastAPI: Modern Python Web APIs"]),
    
    # Combined / natural language
    ("What courses do you have for someone new to programming?", ["Introduction to Git & GitHub", "JavaScript: From Zero to Hero", "Python for Data Science", "SQL for Data Analysts"]),
    ("Looking for scikit-learn or ML", ["Machine Learning with Scikit-Learn"]),
    ("I want to build iOS apps", ["SwiftUI for iOS Development"]),
    ("Containers and orchestration", ["Docker & Kubernetes"]),
    ("Infrastructure as code", ["Terraform for Infrastructure as Code"]),
]


def main():
    # Build title -> course lookup
    title_to_course = {c[0]: c for c in COURSES}
    
    rows = []
    for query, expected_titles in GOLDEN_QUERIES:
        # Get full course info for each match
        matching_courses = []
        for title in expected_titles:
            if title in title_to_course:
                matching_courses.append(title_to_course[title])
        
        # Format answer as list
        answer = format_course_list(matching_courses)
        
        rows.append({
            "query": query,
            "persona": "",
            "answer": answer,
        })
    
    # Write to CSV
    with open("courses_golden_dataset.csv", "w", newline="", encoding="utf-8") as f:
        writer = csv.DictWriter(f, fieldnames=["query", "persona", "answer"])
        writer.writeheader()
        writer.writerows(rows)
    
    print(f"Created courses_golden_dataset.csv with {len(rows)} query-answer pairs")
    print("\nSample rows:")
    for row in rows[:3]:
        print(f"\n  Query: {row['query'][:60]}...")
        print(f"  Answer (first 2 courses): {row['answer'].split(chr(10))[:2]}")


if __name__ == "__main__":
    main()
