[DefaultOutputDestinationSettings = [DestinationDefinition = [Kind = "Reference", QueryName = "DefaultDestination", IsNewTarget = true], UpdateMethod = [Kind = "Replace"], DestinationTypeSettings = [Kind = "Table"]], StagingDefinition = [Kind = "FastCopy"]]
section Section1;
shared DefaultDestination = Lakehouse.Contents([EnableFolding = false]){[workspaceId = "d66779c6-36f1-4577-bce8-d86af7213e55"]}[Data]{[lakehouseId = "8e4c171b-70da-4a07-9179-1db2c8295f64"]}[Data];
[DataDestinations = {[Definition = [Kind = "Reference", QueryName = "Customer_DataDestination", IsNewTarget = true], Settings = [Kind = "Automatic", TypeSettings = [Kind = "Table"]]]}]
shared Customer = let
  Source = Sql.Database("kuldbser555.database.windows.net", "db1"),
  #"Navigation 1" = Source{[Schema = "dbo", Item = "Customer"]}[Data],
  #"Split column by delimiter" = Table.SplitColumn(#"Navigation 1", "CustomerName", Splitter.SplitTextByDelimiter(" "), {"CustomerName.1", "CustomerName.2"}),
  #"Inserted year" = Table.AddColumn(#"Split column by delimiter", "Year", each Date.Year([DateOfBirth]), type number),
  #"Changed column type" = Table.TransformColumnTypes(#"Inserted year", {{"Year", Int64.Type}}),
  #"Inserted conditional column" = Table.AddColumn(#"Changed column type", "memo1", each if [Year] >= 2000 then "Genz" else "Mill"),
  #"Changed column type 1" = Table.TransformColumnTypes(#"Inserted conditional column", {{"memo1", type text}})
in
  #"Changed column type 1";
shared Customer_DataDestination = let
  Pattern = Fabric.Warehouse([CreateNavigationProperties = false, HierarchicalNavigation = true]),
  Navigation_1 = Pattern{[workspaceId = "d66779c6-36f1-4577-bce8-d86af7213e55"]}[Data],
  Navigation_2 = Navigation_1{[warehouseId = "8a7cd1d1-3c8c-424f-bf7f-0b9b09ecba3e"]}[Data],
  Navigation_3 = Navigation_2{[Schema = "dbo"]}[Data],
  TableNavigation = Navigation_3{[Name = "Dim_Customer"]}?[Data]?
in
  TableNavigation;
