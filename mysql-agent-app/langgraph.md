---
config:
  flowchart:
    curve: linear
---
graph TD;
	__start__([<p>__start__</p>]):::first
	analyze_intent(analyze_intent)
	get_relevant_tables(get_relevant_tables)
	generate_sql(generate_sql)
	execute_sql(execute_sql)
	check_chart_needed(check_chart_needed)
	generate_chart(generate_chart)
	synthesize_answer(synthesize_answer)
	__end__([<p>__end__</p>]):::last
	__start__ --> analyze_intent;
	analyze_intent --> get_relevant_tables;
	check_chart_needed --> generate_chart;
	execute_sql -.-> check_chart_needed;
	execute_sql -.-> generate_sql;
	generate_chart --> synthesize_answer;
	generate_sql --> execute_sql;
	get_relevant_tables --> generate_sql;
	synthesize_answer --> __end__;
	classDef default fill:#f2f0ff,line-height:1.2
	classDef first fill-opacity:0
	classDef last fill:#bfb6fc
