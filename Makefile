PYTHON ?= $(shell if [ -x .venv/bin/python ]; then echo .venv/bin/python; elif command -v python3.11 >/dev/null 2>&1; then echo python3.11; elif command -v python3.12 >/dev/null 2>&1; then echo python3.12; else echo python3; fi)
CONFIG ?= configs/freeze.yaml
OUT ?= data/runs.csv

PY_FILES := $(shell find sut mr gen mut base exp tests -name '*.py' | sort)

.PHONY: init-csv check test mr1 pilot e1 stress-e1 e2 e3 stress-e3 e4 all paper spec clean

init-csv:
	$(PYTHON) -m exp.schema --init $(OUT)

check:
	$(PYTHON) -m exp.schema --check $(OUT) --check-freeze $(CONFIG)
	$(PYTHON) -m py_compile $(PY_FILES)
	@echo "[check] Python compilation OK ($(words $(PY_FILES)) files)"

test:
	$(PYTHON) -m pytest -v

mr1:
	$(PYTHON) -m exp.check_mr1 --config $(CONFIG)

pilot:
	$(PYTHON) -m exp.pilot --config $(CONFIG) --out tables/pilot_5_mutants.csv

e1:
	$(PYTHON) -m exp.e1 --config $(CONFIG) --out $(OUT)

stress-e1:
	$(PYTHON) -X dev -m exp.e1_stress --rounds 120 --config $(CONFIG) --out tables/e1_stress_120.csv

e2:
	$(PYTHON) -m exp.e2 --config $(CONFIG) --out $(OUT)

e3:
	$(PYTHON) -m exp.e3 --config $(CONFIG) --out $(OUT)

stress-e3:
	$(PYTHON) -X dev -m exp.e3_stress --config $(CONFIG) --out tables/e2_e3_multiseed_ranking.csv

e4:
	$(PYTHON) -m exp.e4 --config $(CONFIG) --out $(OUT)

all: e1 e2 e3 e4

paper:
	cd paper && PATH="/Library/TeX/texbin:$$PATH" pdflatex -interaction=nonstopmode -halt-on-error paper.tex >/dev/null
	cd paper && PATH="/Library/TeX/texbin:$$PATH" bibtex paper
	cd paper && PATH="/Library/TeX/texbin:$$PATH" pdflatex -interaction=nonstopmode -halt-on-error paper.tex >/dev/null
	cd paper && PATH="/Library/TeX/texbin:$$PATH" pdflatex -interaction=nonstopmode -halt-on-error paper.tex >/dev/null
	$(PYTHON) -c "import pathlib, re; log = pathlib.Path('paper/paper.log').read_text(errors='ignore'); blg = pathlib.Path('paper/paper.blg').read_text(errors='ignore'); assert 'Warning--' not in blg and 'error message' not in blg.lower(), blg; bad = [w for w in ('LaTeX Warning: Citation', 'LaTeX Warning: Reference', 'There were undefined', 'multiply-defined labels') if w in log]; assert not bad, bad; ov = [float(x) for x in re.findall(r'Overfull \\\\hbox \(([0-9.]+)pt too wide\)', log) if float(x) > 2.0]; assert not ov, f'Overfull > 2pt: {ov}'; assert re.search(r'Output written on paper\.pdf \(8 pages,', log), 'paper.pdf is not exact 8 pages'; print('[paper] Build OK: exact 8 pages, 0 bib/ref warnings, 0 overfull > 2.0pt')"
	rm -f paper/paper.aux paper/paper.bbl paper/paper.blg paper/paper.log paper/paper.out paper/paper.toc paper/paper.fls paper/paper.fdb_latexmk paper/paper.synctex.gz

spec:
	cd docs && PATH="/Library/TeX/texbin:$$PATH" xelatex -interaction=nonstopmode -halt-on-error SPEC_Section1.tex >/dev/null
	cd docs && PATH="/Library/TeX/texbin:$$PATH" xelatex -interaction=nonstopmode -halt-on-error SPEC_Section1.tex >/dev/null
	$(PYTHON) -c "import pathlib, re; log = pathlib.Path('docs/SPEC_Section1.log').read_text(errors='ignore'); assert 'Missing character' not in log, 'Missing glyphs in SPEC_Section1.log'; ov = [float(x) for x in re.findall(r'Overfull \\\\hbox \(([0-9.]+)pt too wide\)', log) if float(x) > 2.0]; assert not ov, f'Overfull > 2pt: {ov}'; assert re.search(r'Output written on SPEC_Section1\.pdf \(2 pages', log), 'SPEC_Section1.pdf must be exactly 2 pages'; print('[spec] Build OK: docs/SPEC_Section1.pdf (exact 2 pages, 0 missing glyphs)')"
	rm -f docs/SPEC_Section1.aux docs/SPEC_Section1.log docs/SPEC_Section1.out docs/SPEC_Section1.toc docs/SPEC_Section1.fls docs/SPEC_Section1.fdb_latexmk docs/SPEC_Section1.synctex.gz

clean:
	find . -type d \( -name '__pycache__' -o -name '.pytest_cache' \) -exec rm -rf {} +
	rm -f docs/*.aux docs/*.log docs/*.out docs/*.toc docs/*.fls docs/*.fdb_latexmk docs/*.synctex.gz paper/*.aux paper/*.bbl paper/*.blg paper/*.log paper/*.out paper/*.toc paper/*.fls paper/*.fdb_latexmk paper/*.synctex.gz
