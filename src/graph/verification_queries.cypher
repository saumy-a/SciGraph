// Day 17: Verification and exploration queries.
// Run them one at a time in the Neo4j Browser / Aura Query tool.
// Replace names in angle brackets with real names from YOUR graph (use queries 4-6 to find some).

// 1. Node counts by label
MATCH (n) RETURN labels(n)[0] AS label, count(*) AS nodes ORDER BY nodes DESC;

// 2. Relationship counts by type
MATCH ()-[r]->() RETURN type(r) AS type, count(*) AS relationships ORDER BY relationships DESC;

// 3. Papers per year (does the shape match the collection stats from Day 2?)
MATCH (p:Paper) RETURN p.year AS year, count(*) AS papers ORDER BY year;

// 4. Most mentioned methods
MATCH (p:Paper)-[:MENTIONS]->(m:Method) RETURN m.name AS method, count(p) AS papers ORDER BY papers DESC LIMIT 20;

// 5. Most mentioned datasets
MATCH (p:Paper)-[:MENTIONS]->(d:Dataset) RETURN d.name AS dataset, count(p) AS papers ORDER BY papers DESC LIMIT 20;

// 6. Most mentioned tasks and metrics
MATCH (p:Paper)-[:MENTIONS]->(t:Task) RETURN t.name AS task, count(p) AS papers ORDER BY papers DESC LIMIT 20;
MATCH (p:Paper)-[:MENTIONS]->(m:Metric) RETURN m.name AS metric, count(p) AS papers ORDER BY papers DESC LIMIT 20;

// 7. Methods evaluated on a given dataset, with the supporting paper ids
MATCH (m:Method)-[r:EVALUATED_ON]->(d:Dataset)
WHERE toLower(d.name) = toLower('<dataset name>')
RETURN m.name AS method, r.count AS papers, r.papers AS paper_ids ORDER BY papers DESC LIMIT 25;

// 8. Methods that improve on a given baseline
MATCH (m:Method)-[r:IMPROVES]->(b:Method)
WHERE toLower(b.name) = toLower('<baseline name>')
RETURN m.name AS method, r.count AS papers ORDER BY papers DESC LIMIT 25;

// 9. Most frequently beaten baselines
MATCH (:Method)-[r:IMPROVES]->(b:Method)
RETURN b.name AS baseline, sum(r.count) AS times_beaten ORDER BY times_beaten DESC LIMIT 15;

// 10. A multi-hop path: which methods share a dataset with a given method?
MATCH (m1:Method)-[:EVALUATED_ON]->(d:Dataset)<-[:EVALUATED_ON]-(m2:Method)
WHERE toLower(m1.name) = toLower('<method name>') AND m1 <> m2
RETURN m2.name AS other_method, collect(DISTINCT d.name) AS shared_datasets, count(DISTINCT d) AS n
ORDER BY n DESC LIMIT 15;

// 11. Quality check: names that differ only by case (should return nothing)
MATCH (a:Method), (b:Method)
WHERE elementId(a) < elementId(b) AND toLower(a.name) = toLower(b.name)
RETURN a.name, b.name;

// 12. Quality check: entities that appear in only ONE paper (the long tail; large share = noisy extraction)
MATCH (p:Paper)-[:MENTIONS]->(n)
WITH n, labels(n)[0] AS label, count(p) AS papers
RETURN label, count(CASE WHEN papers = 1 THEN 1 END) AS only_one_paper, count(*) AS total;

// 13. Quality check: papers with no entities at all
MATCH (p:Paper) WHERE NOT (p)-[:MENTIONS]->() RETURN p.id, p.title LIMIT 20;

// 14. Papers that mention the most datasets (good for manual spot checks)
MATCH (p:Paper)-[:MENTIONS]->(d:Dataset)
RETURN p.id AS id, p.title AS title, count(d) AS datasets ORDER BY datasets DESC LIMIT 10;
