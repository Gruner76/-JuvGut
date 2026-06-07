from abloesung.config import AblösungConfig, ColorScheme, PostConfig


class TestColorSchemeDefaults:
    def test_work_color(self):
        assert ColorScheme().work == "FF0070C0"

    def test_reserve_color(self):
        assert ColorScheme().reserve == "FF00B050"

    def test_wachtlokal_color(self):
        assert ColorScheme().wachtlokal == "FF006400"

    def test_zuko1_color(self):
        assert ColorScheme().zuko1 == "FF808080"

    def test_zuko2_color(self):
        assert ColorScheme().zuko2 == "FFFF8C00"

    def test_frozen(self):
        cs = ColorScheme()
        try:
            cs.work = "00000000"
            assert False, "Should be frozen"
        except AttributeError:
            pass


class TestPostConfig:
    def test_creation(self):
        p = PostConfig("HZKO", 2)
        assert p.name == "HZKO"
        assert p.persons == 2

    def test_frozen(self):
        p = PostConfig("Test", 1)
        try:
            p.name = "Changed"
            assert False, "Should be frozen"
        except AttributeError:
            pass


class TestAblösungConfigDefaults:
    def test_wachtkdt(self):
        assert AblösungConfig().wachtkdt == 1

    def test_stv(self):
        assert AblösungConfig().stv == 1

    def test_ada(self):
        assert AblösungConfig().ada == 12

    def test_posts_default_count(self):
        assert len(AblösungConfig().posts) == 4

    def test_posts_default_names(self):
        names = [p.name for p in AblösungConfig().posts]
        assert names == ["HZKO", "Neben", "Reserve", "Pause"]

    def test_posts_default_persons(self):
        counts = [p.persons for p in AblösungConfig().posts]
        assert counts == [2, 2, 2, 6]

    def test_shift_hours(self):
        assert AblösungConfig().shift_hours == 12

    def test_rest_hours(self):
        assert AblösungConfig().rest_hours == 12

    def test_start_hour(self):
        assert AblösungConfig().start_hour == 0

    def test_output(self):
        assert AblösungConfig().output == "abloesung.xlsx"

    def test_names_empty(self):
        assert AblösungConfig().names == []

    def test_colors_is_colorscheme(self):
        assert isinstance(AblösungConfig().colors, ColorScheme)

    def test_template(self):
        assert AblösungConfig().template == "Form_06.071dfi.xlsx"

    def test_dry_run(self):
        assert AblösungConfig().dry_run is False


class TestAblösungConfigCustom:
    def test_custom_values(self):
        cfg = AblösungConfig(
            wachtkdt=2,
            stv=2,
            ada=10,
            posts=[PostConfig("Post1", 3)],
            shift_hours=8,
            rest_hours=16,
            start_hour=0,
            output="custom.xlsx",
            names=["A", "B"],
            dry_run=True,
        )
        assert cfg.wachtkdt == 2
        assert cfg.stv == 2
        assert cfg.ada == 10
        assert len(cfg.posts) == 1
        assert cfg.posts[0].name == "Post1"
        assert cfg.shift_hours == 8
        assert cfg.rest_hours == 16
        assert cfg.start_hour == 0
        assert cfg.output == "custom.xlsx"
        assert cfg.names == ["A", "B"]
        assert cfg.dry_run is True


class TestComputedProperties:
    def test_total_persons_default(self):
        assert AblösungConfig().total_persons == 14

    def test_total_persons_custom(self):
        cfg = AblösungConfig(wachtkdt=2, stv=1, ada=8)
        assert cfg.total_persons == 11

    def test_cycle_hours_default(self):
        assert AblösungConfig().cycle_hours == 24

    def test_cycle_hours_custom(self):
        cfg = AblösungConfig(shift_hours=8, rest_hours=16)
        assert cfg.cycle_hours == 24
