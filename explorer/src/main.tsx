import { render } from "preact";
import { App } from "./App";
import { applyTheme } from "./theme";
import "./styles.css";

applyTheme();
render(<App />, document.getElementById("app")!);
