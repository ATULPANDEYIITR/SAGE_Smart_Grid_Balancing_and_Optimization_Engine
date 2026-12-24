.PHONY: test python-test cpp-test build run clean
build:
	cmake -S . -B build -DBUILD_TESTING=ON
	cmake --build build --parallel
python-test:
	python -m compileall -q main.py sage tests
	python -m unittest discover -s tests -v
cpp-test: build
	ctest --test-dir build --output-on-failure
test: python-test cpp-test
run:
	python main.py
clean:
	python -c "import shutil; shutil.rmtree('build', ignore_errors=True)"
