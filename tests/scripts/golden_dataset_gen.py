import os
import pandas as pd
from dotenv import load_dotenv
from langchain_openai import ChatOpenAI, OpenAIEmbeddings
from langchain_community.document_loaders import DataFrameLoader
from ragas.testset import TestsetGenerator
from ragas.llms import LangchainLLMWrapper
from ragas.embeddings import LangchainEmbeddingsWrapper
from ragas.testset.synthesizers import default_query_distribution

# 1. Load API keys from .env
load_dotenv()

# 2. Load incidents CSV
df = pd.read_csv("incidents.csv").head(50)

# Combine relevant columns into a single content block (include team for more tokens)
df["combined_content"] = df.apply(lambda row: 
    f"Incident ID: {row['id']}\nDescription: {row['description']}\nDate: {row['date']}\nOrganization: {row['organization']}\nTeam: {row['team']}\nApplication: {row['application']}\nSeverity: {row['severity']}\nOutage Duration: {row['outage_duration']} minutes\nTier: {row['Tier']}\n\n", 
    axis=1
)

# Group incidents into longer documents (ragas needs 100+ tokens per doc)
# Combine 3 incidents per document to meet minimum length
chunk_size = 3
chunks = []
for i in range(0, len(df), chunk_size):
    chunk_df = df.iloc[i:i+chunk_size]
    combined = "---\n".join(chunk_df["combined_content"].tolist())
    chunks.append(combined)

# Create a mini dataframe for loading
chunk_df = pd.DataFrame({"content": chunks})
loader = DataFrameLoader(chunk_df, page_content_column="content")
documents = loader.load()

# 3. Initialize Models
generator_llm = LangchainLLMWrapper(ChatOpenAI(model="gpt-4o"))
generator_embeddings = LangchainEmbeddingsWrapper(OpenAIEmbeddings())

# 4. Initialize Generator
# In 2026, Ragas uses a Knowledge Graph internally to create 'Evolution' queries
generator = TestsetGenerator(
    llm=generator_llm, 
    embedding_model=generator_embeddings
)

# 5. Define Query Distribution (Easy, Medium, Hard)
# - SingleHop (Easy): Direct facts
# - MultiHop (Medium/Hard): Requires connecting multiple nodes in the KG
query_dist = default_query_distribution(generator_llm)

# 6. Generate the Dataset
# This will produce: question, contexts, ground_truth, and evolution_type
testset = generator.generate_with_langchain_docs(
    documents, 
    testset_size=10,
    query_distribution=query_dist
)

# 7. Export to CSV
golden_df = testset.to_pandas()
golden_df.to_csv("incidents_golden_dataset.csv", index=False)

print("Golden Dataset Created! Saved to incidents_golden_dataset.csv")

