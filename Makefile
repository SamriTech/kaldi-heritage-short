.PHONY: install validate script radio film clean

install:
	pip install -r requirements.txt

validate:
	python -m pipeline.validate

script:
	python -m pipeline.run --stage script

radio:
	python -m pipeline.run --radio-cut

film:
	python -m pipeline.run

clean:
	rm -rf outputs/tmp outputs/.cache.json runs.jsonl
