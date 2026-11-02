from core import exceptions, models, validation


def test_core_modules_are_importable_without_ui_dependencies() -> None:
    assert all((exceptions, models, validation))
