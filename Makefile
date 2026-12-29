.PHONY: demo test regress replay clean

demo:
	python3 run.py demo

test:
	python3 -m unittest discover -s tests -v

regress:
	python3 run.py regress

replay:
	python3 run.py replay

clean:
	rm -rf results __pycache__ cg/__pycache__ tests/__pycache__
