make:
	pyinstaller --onefile --windowed --icon=siren.ico --name PingMe --distpath dist --workpath build --specpath . index.py