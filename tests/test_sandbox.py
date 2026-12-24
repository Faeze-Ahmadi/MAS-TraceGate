from tracegate.tools.sandbox import DockerSandbox


def test_run_python(tmp_path):
    sandbox = DockerSandbox(tmp_path)

    result = sandbox.run([
        "python", "-c", "print('Hello TraceGate')"
    ])

    assert result["exit_code"] == 0
    assert "Hello TraceGate" in result["stdout"]
    assert result["timed_out"] is False


def test_run_file(tmp_path):
    script = tmp_path / "main.py"
    script.write_text("print(2 + 3)", encoding="utf-8")

    sandbox = DockerSandbox(tmp_path)
    result = sandbox.run(["python", "main.py"])

    assert result["exit_code"] == 0
    assert result["stdout"].strip() == "5"


def test_execution_error(tmp_path):
    sandbox = DockerSandbox(tmp_path)

    result = sandbox.run([
        "python", "-c", "raise ValueError('test error')"
    ])

    assert result["exit_code"] != 0
    assert "ValueError" in result["stderr"]


def test_timeout(tmp_path):
    sandbox = DockerSandbox(tmp_path, timeout=5)

    result = sandbox.run([
        "python", "-c", "import time; time.sleep(60)"
    ])

    assert result["timed_out"] is True
    assert result["exit_code"] == -1


def test_read_only_workspace(tmp_path):
    sandbox = DockerSandbox(tmp_path)

    result = sandbox.run([
        "python", "-c", "open('new.txt', 'w').write('test')"
    ])

    assert result["exit_code"] != 0
    assert not (tmp_path / "new.txt").exists()


def test_network_disabled(tmp_path):
    sandbox = DockerSandbox(tmp_path)

    result = sandbox.run([
        "python", "-c",
        "import socket; socket.create_connection(('1.1.1.1', 443), timeout=3)"
    ])

    assert result["exit_code"] != 0
    assert result["timed_out"] is False