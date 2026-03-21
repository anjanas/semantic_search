#!/usr/bin/env python3
"""Generate a dataset of technical/programming courses with varied description lengths."""

import csv
import random

# Course data: (author, title, short_description, long_description_segments, duration_options, difficulty)
COURSES = [
    ("Sarah Chen", "Python for Data Science", 
     "Master Python fundamentals and data analysis with pandas, NumPy, and matplotlib.",
     ["Python has become the lingua franca of data science. This comprehensive course takes you from zero to proficient in data manipulation, visualization, and analysis.\n\n",
      "We begin with Python fundamentals: variables, data types, control flow, and functions. You'll learn to write clean, readable code that follows PEP 8 standards.\n\n",
      "The second module covers NumPy, the foundation of numerical computing in Python. Master array operations, broadcasting, and vectorization for high-performance computations.\n\n",
      "Pandas is where the magic happens. You'll learn to load, clean, transform, and analyze tabular data. We cover merging, grouping, pivoting, and time series operations.\n\n",
      "Visualization with matplotlib and seaborn brings your data to life. Create publication-quality plots, histograms, scatter plots, and heatmaps.\n\n",
      "The final project involves analyzing a real-world dataset: cleaning messy data, performing exploratory analysis, and presenting insights through visualizations.\n\n"],
     ["4 weeks", "6 weeks", "8 weeks"], ["Beginner", "Intermediate"]),
    
    ("Marcus Johnson", "React & TypeScript Mastery",
     "Build modern web applications with React 18 and TypeScript.",
     ["React has revolutionized frontend development. This course teaches you to build scalable, maintainable applications using React 18's latest features.\n\n",
      "TypeScript adds static typing to JavaScript, catching errors before runtime. We'll integrate TypeScript throughout the course for type-safe React development.\n\n",
      "Learn component architecture: functional components, hooks, and custom hooks. Understand useState, useEffect, useContext, and useReducer in depth.\n\n",
      "State management evolves from local state to Context API to Redux Toolkit. We'll discuss when to use each approach and how to structure your application.\n\n",
      "Routing with React Router v6, form handling with React Hook Form, and data fetching with TanStack Query (React Query) round out the core curriculum.\n\n",
      "Testing with Vitest and React Testing Library ensures your components work correctly. We cover unit tests, integration tests, and mocking.\n\n",
      "Performance optimization: memoization, lazy loading, code splitting, and virtualization for large lists. Build apps that feel instant.\n\n",
      "The capstone project is a full-stack application: a task management tool with authentication, real-time updates, and offline support.\n\n"],
     ["6 weeks", "10 weeks", "12 weeks"], ["Intermediate", "Advanced"]),
    
    ("Elena Rodriguez", "AWS Solutions Architect",
     "Design and deploy scalable systems on Amazon Web Services.",
     ["AWS dominates cloud computing. This course prepares you for the AWS Solutions Architect Associate certification while teaching practical architecture skills.\n\n",
      "We start with the fundamentals: EC2, S3, VPC, and IAM. Understand regions, availability zones, and how to design for high availability.\n\n",
      "Compute services: EC2 instance types, Auto Scaling Groups, Lambda, ECS, and EKS. Choose the right compute model for each workload.\n\n",
      "Storage: S3 storage classes, EBS volumes, EFS, and Glacier. Learn lifecycle policies, versioning, and cross-region replication.\n\n",
      "Databases: RDS, DynamoDB, ElastiCache, and Aurora. Compare relational vs. NoSQL and when to use each.\n\n",
      "Networking: VPC design, subnets, security groups, NACLs, Route 53, CloudFront, and API Gateway. Build secure, performant architectures.\n\n",
      "Security: IAM policies, roles, KMS, Secrets Manager, and security best practices. Defense in depth.\n\n",
      "Monitoring: CloudWatch, X-Ray, and CloudTrail. Observability from metrics to distributed tracing.\n\n",
      "Each module includes hands-on labs. By the end, you'll have designed and deployed a multi-tier web application on AWS.\n\n"],
     ["8 weeks", "12 weeks", "16 weeks"], ["Intermediate", "Advanced"]),
    
    ("David Kim", "Machine Learning with Scikit-Learn",
     "Practical machine learning using Python and scikit-learn.",
     ["Machine learning is transforming industries. This course gives you hands-on experience with the most widely used ML library: scikit-learn.\n\n",
      "We cover the full ML pipeline: data preparation, model selection, training, evaluation, and deployment. Every concept is demonstrated with real datasets.\n\n",
      "Supervised learning: linear and logistic regression, decision trees, random forests, gradient boosting (XGBoost, LightGBM), and support vector machines.\n\n",
      "Unsupervised learning: k-means clustering, hierarchical clustering, DBSCAN, and dimensionality reduction with PCA and t-SNE.\n\n",
      "Feature engineering: handling missing values, encoding categorical variables, scaling, and creating new features. Data quality determines model quality.\n\n",
      "Model evaluation: accuracy, precision, recall, F1, ROC curves, cross-validation, and hyperparameter tuning with GridSearchCV.\n\n",
      "We discuss bias, fairness, and interpretability. Responsible ML is not optional.\n\n",
      "The final project: build an end-to-end ML system that predicts customer churn, from raw data to deployed API.\n\n"],
     ["5 weeks", "8 weeks", "10 weeks"], ["Intermediate", "Advanced"]),
    
    ("Priya Sharma", "Docker & Kubernetes",
     "Containerize applications and orchestrate them at scale.",
     ["Containers have changed how we build and ship software. This course covers Docker and Kubernetes from basics to production.\n\n",
      "Docker: images, containers, Dockerfile best practices, multi-stage builds, and Docker Compose for local development.\n\n",
      "Kubernetes fundamentals: pods, deployments, services, ConfigMaps, and Secrets. Understand the declarative model.\n\n",
      "Scaling: Horizontal Pod Autoscaler, resource requests and limits, and cluster sizing. Run cost-effective workloads.\n\n",
      "Networking: Services (ClusterIP, NodePort, LoadBalancer), Ingress, and network policies. Control traffic flow.\n\n",
      "Stateful workloads: PersistentVolumes, StatefulSets, and running databases in Kubernetes.\n\n",
      "Helm charts for packaging and deploying applications. Create reusable, parameterized deployments.\n\n",
      "Security: RBAC, Pod Security Standards, and securing the supply chain. Production-ready from day one.\n\n"],
     ["4 weeks", "6 weeks", "8 weeks"], ["Intermediate", "Advanced"]),
    
    ("James Wilson", "SQL for Data Analysts",
     "Write efficient queries and analyze data with SQL.",
     ["SQL is essential for anyone working with data. Learn to query databases effectively and extract insights.\n\n",
      "SELECT, WHERE, ORDER BY, LIMIT. The building blocks of every query. Master filtering and sorting.\n\n",
      "JOINs: INNER, LEFT, RIGHT, FULL. Combine data from multiple tables. Understand when each join type applies.\n\n",
      "Aggregations: COUNT, SUM, AVG, MIN, MAX. GROUP BY and HAVING for summary statistics.\n\n",
      "Window functions: ROW_NUMBER, RANK, LAG, LEAD. Analyze data without collapsing rows.\n\n",
      "CTEs and subqueries for complex logic. Write readable, maintainable SQL.\n\n",
      "Performance: indexes, query plans, and optimization. Make slow queries fast.\n\n"],
     ["2 weeks", "3 weeks", "4 weeks"], ["Beginner", "Intermediate"]),
    
    ("Anna Kowalski", "Rust Systems Programming",
     "Learn Rust for safe, fast systems programming.",
     ["Rust offers memory safety without garbage collection. This course teaches Rust from first principles to building real systems.\n\n",
      "Ownership, borrowing, and lifetimes: Rust's core innovation. Understand why Rust prevents entire classes of bugs.\n\n",
      "Structs, enums, pattern matching, and traits. Build expressive, type-safe abstractions.\n\n",
      "Error handling with Result and Option. No null, no exceptions—explicit error propagation.\n\n",
      "Concurrency: threads, channels, and async/await. Fearless concurrency in practice.\n\n",
      "Build a CLI tool, a web server, or a game. Apply Rust to real projects.\n\n"],
     ["6 weeks", "8 weeks", "10 weeks"], ["Intermediate", "Advanced"]),
    
    ("Omar Hassan", "GraphQL APIs with Node.js",
     "Design and implement GraphQL APIs using Node.js and Apollo.",
     ["GraphQL provides a flexible, efficient alternative to REST. Build APIs that clients love.\n\n",
      "Schema design: types, queries, mutations, and subscriptions. Model your domain in GraphQL.\n\n",
      "Resolvers: fetch data from databases, REST APIs, or microservices. Compose data from multiple sources.\n\n",
      "Apollo Server with Node.js and Express. Set up a production-ready GraphQL server.\n\n",
      "Authentication and authorization. Secure your API with JWT and role-based access.\n\n",
      "Caching, batching, and performance. Make your API fast at scale.\n\n"],
     ["3 weeks", "4 weeks", "5 weeks"], ["Intermediate"]),
    
    ("Lisa Park", "Introduction to Git & GitHub",
     "Version control and collaboration with Git.",
     ["Git is the standard for version control. Learn to track changes, collaborate, and manage code professionally.\n\n",
      "Commits, branches, merges, and rebases. Understand the Git workflow.\n\n",
      "GitHub: pull requests, code review, issues, and Actions. Collaborate effectively.\n\n",
      "Resolving merge conflicts. Handle them like a pro.\n\n"],
     ["1 week", "2 weeks"], ["Beginner"]),
    
    ("Thomas Mueller", "Go: Building Cloud Services",
     "Build scalable backend services with Go.",
     ["Go excels at building concurrent, networked services. This course teaches Go for backend development.\n\n",
      "Syntax, types, and idiomatic Go. Learn the language the Go way.\n\n",
      "Goroutines and channels. Concurrency made simple.\n\n",
      "HTTP servers, middleware, and routing. Build REST and gRPC APIs.\n\n",
      "Database access with database/sql and GORM. Persist your data.\n\n",
      "Testing, profiling, and deployment. Production-ready Go services.\n\n"],
     ["5 weeks", "6 weeks", "8 weeks"], ["Intermediate", "Advanced"]),
    
    ("Yuki Tanaka", "Cybersecurity Fundamentals",
     "Essential security concepts for developers.",
     ["Security is everyone's responsibility. Learn to build and deploy secure applications.\n\n",
      "Threat modeling: identify risks before they become incidents.\n\n",
      "Authentication: passwords, OAuth, OIDC, and MFA. Implement secure auth.\n\n",
      "Encryption: symmetric, asymmetric, TLS. Protect data in transit and at rest.\n\n",
      "OWASP Top 10: SQL injection, XSS, CSRF, and more. Avoid common vulnerabilities.\n\n",
      "Secure development practices. Shift left on security.\n\n"],
     ["4 weeks", "6 weeks"], ["Beginner", "Intermediate"]),
    
    ("Rachel Green", "SwiftUI for iOS Development",
     "Build beautiful iOS apps with SwiftUI.",
     ["SwiftUI is Apple's declarative UI framework. Create stunning iOS apps with less code.\n\n",
      "Views, modifiers, and layout. Compose interfaces from building blocks.\n\n",
      "State management: @State, @Binding, @ObservedObject, @StateObject. Keep your UI in sync.\n\n",
      "Navigation: NavigationStack, sheets, and fullScreenCover. Structure your app's flow.\n\n",
      "Data persistence with SwiftData. Store and retrieve user data.\n\n",
      "Networking with async/await. Fetch data from APIs.\n\n"],
     ["6 weeks", "8 weeks", "10 weeks"], ["Beginner", "Intermediate"]),
    
    ("Carlos Mendez", "FastAPI: Modern Python Web APIs",
     "Build high-performance APIs with FastAPI.",
     ["FastAPI combines speed, simplicity, and automatic documentation. Build APIs that scale.\n\n",
      "Path operations, request validation, and dependency injection. FastAPI's core features.\n\n",
      "Pydantic models for request/response validation. Type hints everywhere.\n\n",
      "Async support. Handle thousands of concurrent requests.\n\n",
      "OpenAPI and Swagger UI. Automatic API documentation.\n\n",
      "Testing with pytest. Reliable, maintainable tests.\n\n"],
     ["2 weeks", "3 weeks", "4 weeks"], ["Intermediate"]),
    
    ("Nina Petrov", "C++ for Game Development",
     "High-performance game programming with C++.",
     ["C++ powers most AAA games. Learn the language and patterns used in game engines.\n\n",
      "Memory management: stack vs heap, smart pointers, RAII. Control resources precisely.\n\n",
      "Templates and metaprogramming. Write generic, zero-cost abstractions.\n\n",
      "Game loops, delta time, and frame-independent movement. The fundamentals of real-time simulation.\n\n",
      "Entity-Component-System architecture. Design scalable game logic.\n\n",
      "Integration with graphics APIs. Understand the pipeline from code to pixels.\n\n"],
     ["10 weeks", "12 weeks", "16 weeks"], ["Advanced"]),
    
    ("Alex Turner", "JavaScript: From Zero to Hero",
     "Complete JavaScript course for beginners.",
     ["JavaScript runs the web. Master the language that powers millions of websites.\n\n",
      "Variables, functions, arrays, and objects. The building blocks of JS.\n\n",
      "Asynchronous JavaScript: callbacks, promises, async/await. Handle I/O effectively.\n\n",
      "DOM manipulation and events. Make web pages interactive.\n\n",
      "ES6+ features: arrow functions, destructuring, spread, modules. Modern JavaScript.\n\n"],
     ["4 weeks", "6 weeks", "8 weeks"], ["Beginner"]),
    
    ("Sofia Andersson", "Terraform for Infrastructure as Code",
     "Manage cloud infrastructure with Terraform.",
     ["Infrastructure as Code enables reproducible, version-controlled deployments. Terraform is the leading tool.\n\n",
      "HCL syntax, resources, and providers. Declare your infrastructure.\n\n",
      "State management: local, remote, and workspaces. Collaborate safely.\n\n",
      "Modules for reusability. Build a library of infrastructure components.\n\n",
      "AWS, GCP, and Azure providers. Multi-cloud from one codebase.\n\n",
      "Best practices: structure, naming, and security. Production-grade Terraform.\n\n"],
     ["4 weeks", "5 weeks", "6 weeks"], ["Intermediate", "Advanced"]),
]

def generate_long_description(segments, target_lines):
    """Generate a long description (100-500 lines) with varied, non-repetitive content."""
    result = []
    lines_written = 0
    segment_index = 0
    while lines_written < target_lines:
        segment = segments[segment_index % len(segments)]
        result.append(segment)
        lines_written += segment.count("\n") + 1
        segment_index += 1
        # Add filler paragraphs for variety
        if random.random() < 0.2 and lines_written < target_lines:
            fillers = [
                "\n\nThroughout the course, you'll work on hands-on exercises that reinforce each concept. Our project-based approach ensures you can apply what you learn immediately.\n\n",
                "\n\nAll code examples are available in a companion GitHub repository. You can clone, run, and modify them as you follow along. The repository is updated with each course revision.\n\n",
                "\n\nWe've designed the curriculum based on feedback from thousands of students and hiring managers. The skills you learn are directly applicable to real-world development roles.\n\n",
                "\n\nPrerequisites are kept minimal—we'll cover everything you need. If you have basic computer literacy and curiosity, you're ready to start.\n\n",
                "\n\nEach module builds on the previous one. We recommend completing them in order, but the course structure allows some flexibility for those with prior experience.\n\n",
            ]
            filler = random.choice(fillers)
            result.append(filler)
            lines_written += filler.count("\n") + 1
    return "".join(result)

def main():
    rows = []
    
    for author, title, short_desc, long_segments, durations, difficulties in COURSES:
        # Vary description length: ~40% short (5-10 lines), ~60% long (100-500 lines)
        if random.random() < 0.45:
            # Short: 5-10 lines (each "line" is a sentence or two)
            line_count = random.randint(5, 10)
            desc = short_desc
            for _ in range(line_count - 1):
                desc += "\n\n" + random.choice([
                    "Hands-on projects reinforce every concept.",
                    "Suitable for self-paced learning.",
                    "Includes downloadable resources and code samples.",
                    "Taught by industry professionals with real-world experience.",
                    "Certificate of completion included.",
                    "Lifetime access to course materials.",
                    "Community support via Discord.",
                    "Weekly live Q&A sessions available.",
                ])
        else:
            # Long: 100-500 lines
            target_lines = random.randint(100, 500)
            desc = generate_long_description(long_segments, target_lines)
        
        duration = random.choice(durations)
        difficulty = random.choice(difficulties)
        
        rows.append({
            "author": author,
            "title": title,
            "description": desc,
            "duration": duration,
            "difficulty": difficulty,
        })
    
    # Shuffle for variety
    random.shuffle(rows)
    
    # Write CSV (handle multiline descriptions with quoting)
    with open("courses.csv", "w", newline="", encoding="utf-8") as f:
        writer = csv.DictWriter(f, fieldnames=["author", "title", "description", "duration", "difficulty"])
        writer.writeheader()
        writer.writerows(rows)
    
    print(f"Created courses.csv with {len(rows)} courses")
    short_count = sum(1 for r in rows if r["description"].count("\n") < 20)
    long_count = len(rows) - short_count
    print(f"  - Short descriptions (5-10 lines): {short_count}")
    print(f"  - Long descriptions (100-500 lines): {long_count}")

if __name__ == "__main__":
    random.seed(42)
    main()
