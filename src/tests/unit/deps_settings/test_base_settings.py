from deps_message_flow.common.deps_settings.base_settings import BaseSettings


def test_base_settings():
    base_settings = BaseSettings()

    assert hasattr(base_settings, "_BaseSettings__config")
    assert base_settings.dict() == {}
    assert base_settings.model_dump(mode="json") == {}
    assert base_settings.model_dump(mode="python") == {}
