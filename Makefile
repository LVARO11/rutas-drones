PYTHON ?= python3

.PHONY: run test rapido instancias limpiar

run:
	$(PYTHON) main.py

test:
	$(PYTHON) -m unittest discover -v -s tests -t .

rapido:
	$(PYTHON) main.py --rapido

instancias:
	$(PYTHON) generar_instancias.py

limpiar:
	rm -f resultados/*_rapido.*
