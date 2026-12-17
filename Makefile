test:
	python3 -m unittest discover -s tests -v
gen:
	python3 src/uvm_gen.py examples/sync_fifo_spec.json examples/generated
