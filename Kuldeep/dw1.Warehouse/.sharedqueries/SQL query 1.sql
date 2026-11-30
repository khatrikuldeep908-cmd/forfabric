
CREATE TABLE dbo.Cust (
    CustomerID INT NOT NULL,
    FullName VARCHAR(100) MASKED WITH (FUNCTION = 'partial(1, "XXX", 1)') NULL,
    Email VARCHAR(255) MASKED WITH (FUNCTION = 'email()') NULL,
    AnnualSalary INT MASKED WITH (FUNCTION = 'random(30000, 150000)') NULL,
    SSN CHAR(11) MASKED WITH (FUNCTION = 'default()') NULL
);

insert into dbo.Cust values(1,'kuldeep','abc@mymail.com',5789002,'rrttwueiir')
grant select  on dbo.Cust to [boa1@khatrikuldeep101gmail.onmicrosoft.com]
deny select on Dim_Customer to [boa1@khatrikuldeep101gmail.onmicrosoft.com]

select * from dbo.Cust