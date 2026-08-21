.PHONY: test demo audit clean

OUTPUT_DIR ?= results/demo

test:
	python3 -m unittest discover -s tests -p 'test_*.py' -v
	$(CC) -std=c11 -O3 -Wall -Wextra -Werror -Wpedantic -I target target/ftl.c target/ftl_bench.c -o /tmp/ai-ftl-baseline-test
	/tmp/ai-ftl-baseline-test --self-test

audit:
	python3 -m ai_systems_agent audit --candidate candidates/direct-index-accepted.json

demo:
	./scripts/run_demo.sh "$(OUTPUT_DIR)"

clean:
	python3 -c 'import shutil; shutil.rmtree("results", ignore_errors=True)'
