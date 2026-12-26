EXPECTED_SOCIALS = {
    "GitHub": "https://github.com/fatykhov-artem",
    "Telegram": "https://t.me/fatykhov_tech",
    "Хабр": "https://habr.com/ru/users/fatykhov_tech/",
}


def test_home_social_links(env):
    response = env.client.get("/api/home")
    assert response.status_code == 200
    home = response.json()

    socials = home["hero"]["socials"]
    assert {item["label"]: item["href"] for item in socials} == EXPECTED_SOCIALS
    assert all(item["newTab"] is True for item in socials)

    assert home["hero"]["handle"]["href"] == "https://t.me/fatykhov_tech"
    assert home["hero"]["handle"]["newTab"] is True

    footer_links = {item["label"]: item for item in home["footer"]["links"]}
    for label, href in EXPECTED_SOCIALS.items():
        assert footer_links[label]["href"] == href
        assert footer_links[label]["newTab"] is True
