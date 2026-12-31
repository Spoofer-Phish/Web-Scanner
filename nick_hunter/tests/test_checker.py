from checker import PATH, read_sites, build_url

def test_read_sites_returns_list():
    number_of_elements = 5
    list_sites = read_sites(PATH)

    assert isinstance(list_sites, list)
    assert isinstance(list_sites[0], dict)
    assert len(list_sites) >= number_of_elements

def test_first_site_is_github():
    list_sites = read_sites(PATH)

    assert list_sites[0]["name"] == 'GitHub'

def test_build_url_inserts_nick():
    github_site = read_sites(PATH)[0]
    assert isinstance(github_site, dict)

    nick = "John"
    url = build_url(github_site, nick)
    assert url == f"https://api.github.com/users/{nick}"

def test_build_url_escapes_special_characters():
    github_site = read_sites(PATH)[0]
    assert isinstance(github_site, dict)

    nick = "a/b c"
    special_characters = "a%2Fb%20c"
    url = build_url(github_site, nick)
    assert url == f"https://api.github.com/users/{special_characters}"

def test_build_url_uses_profile_url_when_check_url_is_null():
    site = {"check_url": None, "profile_url": "https://example.com/{nick}"}

    url = build_url(site, "John")
    assert url == "https://example.com/John"
