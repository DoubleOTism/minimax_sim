[app]
title = minimax_sim
project_dir = .
input_file = main.py
exec_directory = .
icon = icon.png
project_file =

[python]
packages = Nuitka[onefile]==4.1.1

[qt]
qml_files =
excluded_qml_plugins =
modules =
plugins =

[nuitka]
mode = onefile
extra_args = --quiet --noinclude-qt-translations --include-package-data=minimax_sim --assume-yes-for-downloads
