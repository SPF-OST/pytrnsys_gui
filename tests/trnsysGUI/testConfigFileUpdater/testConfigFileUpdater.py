import pathlib as _pl
import shutil as _su

import trnsysGUI as _tg
import trnsysGUI.configFileUpdater as _cfu


class TestConfigFile:
    def testUpdateEmptyConfig(self) -> None:

        dataDirPath = _pl.Path(__file__).parent / "data" / "new"
        actualConfigFilePath = dataDirPath / "input" / "TTES" / "run.config"
        expectedConfigFilePath = dataDirPath / "expected" / "run.config"

        actualConfigFilePath.unlink(missing_ok=True)
        actualConfigFilePath.touch()

        configFile = _cfu.ConfigFileUpdater(actualConfigFilePath)
        configFile.updateConfig()

        assert (
            self._getContentsWithLocalPathsReplaced(actualConfigFilePath)
            == expectedConfigFilePath.read_text()
        )

    def testUpdateExistingConfig(self) -> None:

        dataDirPath = _pl.Path(__file__).parent / "data" / "existing"
        inputConfigFilePath = dataDirPath / "input" / "TTES" / "run.config"
        actualConfigFilePath = dataDirPath / "actual" / "TTES" / "run.config"
        expectedConfigFilePath = dataDirPath / "expected" / "run.config"

        actualContainingDirPath = actualConfigFilePath.parent
        if actualContainingDirPath.exists():
            _su.rmtree(actualContainingDirPath)

        inputContainingDirPath = inputConfigFilePath.parent
        _su.copytree(inputContainingDirPath, actualContainingDirPath)

        actualConfigFilePath.unlink(missing_ok=True)
        actualConfigFilePath.touch()

        configFile = _cfu.ConfigFileUpdater(actualConfigFilePath)
        configFile.updateConfig()

        assert (
            self._getContentsWithLocalPathsReplaced(actualConfigFilePath)
            == expectedConfigFilePath.read_text()
        )

    @staticmethod
    def _getContentsWithLocalPathsReplaced(filePath: _pl.Path) -> str:
        pathToReplace = _pl.Path(_tg.__file__).parents[2]
        replacementPath = r"C:\actions-runner\_work\pytrnsys_gui"
        content = filePath.read_text()
        contentWithPathReplaced = content.replace(
            str(pathToReplace), replacementPath
        )
        return contentWithPathReplaced


class TestEnergySources:
    """With the block ES, "Update run.config" includes the library ddcks of the energy sources (#664)."""

    @staticmethod
    def _createProject(parentDirPath: _pl.Path) -> _pl.Path:
        inputDirPath = (
            _pl.Path(__file__).parent / "data" / "new" / "input" / "TTES"
        )
        projectDirPath = parentDirPath / "TTES"
        _su.copytree(inputDirPath, projectDirPath)
        configFilePath = projectDirPath / "run.config"
        configFilePath.unlink(missing_ok=True)
        return configFilePath

    def testLibraryDdcksAreAddedOnceBeforeEnd(
        self, tmp_path  # pylint: disable=invalid-name
    ) -> None:
        configFilePath = self._createProject(tmp_path)
        configFilePath.touch()

        _cfu.ConfigFileUpdater(configFilePath).updateConfig(True)
        _cfu.ConfigFileUpdater(configFilePath).updateConfig(True)

        lines = configFilePath.read_text().splitlines()
        libraryDirPath = _cfu.getDdckLibraryDirPath()
        assert lines.count(f'string LIBRARY$ "{libraryDirPath}"') == 1
        assert lines.index(f'string LIBRARY$ "{libraryDirPath}"') == (
            lines.index(f'string PROJECT$ "{configFilePath.parent / "ddck"}"')
            + 1
        )
        assert lines[-8:] == [
            "# energy sources (block ES), pytrnsys_gui#657",
            "bool addAutomaticEnergySources True",
            "LIBRARY$ Currencies_Library_SPF/currencies_nnc global",
            "LIBRARY$ EnergySources_Library_SPF/ES_mass_nnc global",
            "LIBRARY$ EnergySources_Library_SPF/ES_PE_nnc global",
            "LIBRARY$ EnergySources_Library_SPF/ES_CO2_nnc global",
            "LIBRARY$ EnergySources_Library_SPF/ES_cost_nnc global",
            "PROJECT$ generic\\end",
        ]

    def testExistingVariableAndLinesAreKept(
        self, tmp_path  # pylint: disable=invalid-name
    ) -> None:
        configFilePath = self._createProject(tmp_path)
        libraryDirPath = _cfu.getDdckLibraryDirPath()
        configFilePath.write_text(
            f'string COMMON$ "{libraryDirPath}"\n'
            "bool addAutomaticEnergySources False\n"
            "#COMMON$ EnergySources_Library_SPF\\ES_mass_nnc global\n"
            "COMMON$ EnergySources_Library_SPF/es_pe_nnc global\n"
        )

        _cfu.ConfigFileUpdater(configFilePath).updateConfig(True)

        text = configFilePath.read_text()
        assert "LIBRARY$" not in text
        assert "bool addAutomaticEnergySources False" in text
        assert text.count("ES_mass_nnc") == 1
        assert text.count("es_pe_nnc") + text.count("ES_PE_nnc") == 1
        assert "COMMON$ EnergySources_Library_SPF/ES_CO2_nnc global" in text
        assert "COMMON$ EnergySources_Library_SPF/ES_cost_nnc global" in text
        assert "COMMON$ Currencies_Library_SPF/currencies_nnc global" in text

    def testExistingCurrenciesLineIsKept(
        self, tmp_path  # pylint: disable=invalid-name
    ) -> None:
        configFilePath = self._createProject(tmp_path)
        libraryDirPath = _cfu.getDdckLibraryDirPath()
        configFilePath.write_text(
            f'string COMMON$ "{libraryDirPath}"\n'
            "COMMON$ Currencies_Library_SPF\\Currencies_nnc global\n"
        )

        _cfu.ConfigFileUpdater(configFilePath).updateConfig(True)
        _cfu.ConfigFileUpdater(configFilePath).updateConfig(True)

        text = configFilePath.read_text()
        assert text.lower().count("currencies_nnc") == 1
        assert "COMMON$ Currencies_Library_SPF\\Currencies_nnc global" in text

    def testNothingIsAddedWithoutTheBlock(
        self, tmp_path  # pylint: disable=invalid-name
    ) -> None:
        configFilePath = self._createProject(tmp_path)
        configFilePath.touch()

        _cfu.ConfigFileUpdater(configFilePath).updateConfig()

        assert "EnergySources" not in configFilePath.read_text()
