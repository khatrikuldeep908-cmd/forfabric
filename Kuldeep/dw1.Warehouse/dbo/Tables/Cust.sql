CREATE TABLE [dbo].[Cust] (
    [CustomerID]   INT                                                           NOT NULL,
    [FullName]     VARCHAR (100) MASKED WITH (FUNCTION = 'partial(1, "XXX", 1)') NULL,
    [Email]        VARCHAR (255) MASKED WITH (FUNCTION = 'email()')              NULL,
    [AnnualSalary] INT MASKED WITH (FUNCTION = 'random(30000, 150000)')          NULL,
    [SSN]          CHAR (11) MASKED WITH (FUNCTION = 'default()')                NULL
);


GO