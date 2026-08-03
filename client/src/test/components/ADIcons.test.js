import React from "react";
import { render } from "@testing-library/react";
import "@testing-library/jest-dom";
import CustomIcon from "../../components/ADIcons/custom-icon";

const customIconArray = [
  "askData",
  "search",
  "question",
  "csv",
  "grid",
  "menu",
  "delete",
  "xls",
  "folder",
  "edit",
  "addCircle",
  "time",
  "google",
  "linkedIn",
  "github",
  "arrow",
  "Mongo db",
  "Apache Drill",
  "table",
  "default"
];

describe("CustomIcon component", () => {
  it("renders the component with passed prop name without errors", () => {
    customIconArray.forEach((icon) => {
      render(<CustomIcon name={icon} />);
    });
  });
});
