from SynthIQ.backend.agents import (
    build_search_agent,
    build_reader_agent,
    writer_chain,
    critic_chain
)

def run_research_pipeline(topic: str) -> dict:

    state = {}

    # detect language (simple logic)
    language = "hindi" if "hindi" in topic.lower() or "हिंदी" in topic else "english"

    print("\n" + "=" * 50)

    # search agent
    search_agent = build_search_agent()
    search_result = search_agent.invoke({
        "messages": [
            ("user", f"Find recent, reliable, and detailed information about: {topic}")
        ]
    })

    state["search_results"] = search_result["messages"][-1].content
    print(state['search_results'])

    print("\n" + "=" * 50)

    # reader agent
    reader_agent = build_reader_agent()
    reader_result = reader_agent.invoke({
        "messages": [
            ("user",
             f"Based on the following search results about: {topic}, "
             f"pick the most relevant URLs and scrape it for deeper content.\n\n"
             f"Search Results:\n{state['search_results'][:800]}"
            )
        ]
    })

    state["scraped_content"] = reader_result["messages"][-1].content
    print(state['scraped_content'])

    print("\n" + "=" * 50)

    # writer chain (FIXED)
    research_combined = (
        f"SEARCH RESULTS:\n{state['search_results']}\n\n"
        f"DETAILED SCRAPED CONTENT:\n{state['scraped_content']}"
    )

    state['report'] = writer_chain.invoke({
        "topic": topic,
        "research": research_combined,
        "language": language
    })

    print(state['report'])

    print("\n" + "=" * 50)

    # critic chain (FIXED)
    state['feedback'] = critic_chain.invoke({
        "report": state['report'],
        "language": language
    })

    print(state["feedback"])

    return state


if __name__ == "__main__":
    topic = input("\nEnter a Research Topic: ")
    run_research_pipeline(topic)