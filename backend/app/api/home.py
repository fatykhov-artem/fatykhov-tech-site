from fastapi import APIRouter

from app.schemas.home import Footer, Hero, HomeContent, Link, SocialLink

router = APIRouter(prefix="/api", tags=["home"])

SOCIALS = [
    SocialLink(
        icon="habr",
        label="Хабр",
        href="https://habr.com/ru/users/fatykhov_tech/",
    ),
    SocialLink(
        icon="github",
        label="GitHub",
        href="https://github.com/fatykhov-artem",
    ),
    SocialLink(
        icon="telegram",
        label="Telegram",
        href="https://t.me/fatykhov_tech",
    ),
]

HOME_CONTENT = HomeContent(
    hero=Hero(
        heading=["Всё о моих проектах", "планах"],
        subtitle=["Engineering Leadership", "Software Engineering & AI"],
        handle=Link(
            label="@fatykhov_tech",
            href="https://t.me/fatykhov_tech",
            new_tab=True,
        ),
        socials=SOCIALS,
        action=Link(
            label="Перейти к моим проектам",
            href="#publications",
            id="projects-button",
        ),
        id="main-heading",
        canvas_id="hero-art",
        node="11:74",
        content_node="11:225",
    ),
    footer=Footer(
        label="Fatykhov Tech",
        node="11:235",
        links=[
            Link(
                label=SOCIALS[2].label,
                href=SOCIALS[2].href,
                new_tab=True,
            ),
            Link(
                label=SOCIALS[0].label,
                href=SOCIALS[0].href,
                new_tab=True,
            ),
            Link(
                label=SOCIALS[1].label,
                href=SOCIALS[1].href,
                new_tab=True,
            ),
        ],
    ),
)


@router.get("/home", response_model=HomeContent, summary="Home page layout content")
async def get_home_page() -> HomeContent:
    return HOME_CONTENT
