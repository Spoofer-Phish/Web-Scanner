from checker import PATH, read_sites

def test_read_sites_returns_list():
    number_of_elements = 5
    list_sites = read_sites(PATH)

    assert isinstance(list_sites, list)
    assert isinstance(list_sites[0], dict)
    assert len(list_sites) >= number_of_elements

def test_first_site_is_github():
    list_sites = read_sites(PATH)

    assert list_sites[0]["name"] == 'GitHub'
