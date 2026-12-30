from typer.testing import CliRunner

from cli import app

runner = CliRunner()

def test_valid_nick_is_printed():
    test_text = "ala123"
    result = runner.invoke (app, test_text)
    
    assert result.exit_code == 0
    assert test_text in result.output

def test_nick_with_space_is_rejected():
    test_text = ["ala 123"]
    result = runner.invoke (app, test_text)
        
    assert result.exit_code == 2

def test_too_long_nick_is_rejected():
    test_text = "a" * 51
    result = runner.invoke (app, test_text)
        
    assert result.exit_code == 2

def test_nick_with_max_length_is_accepted():
    test_text = "a" * 50
    result = runner.invoke (app, test_text)
        
    assert result.exit_code == 0
    assert test_text in result.output

def test_missing_nick_shows_error():
    test_text = []
    result = runner.invoke (app, test_text)
        
    assert result.exit_code == 2
