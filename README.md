## universal store bot

Telegram bot for interaction between customers and the store.

## opportunities for the parties

#### Administrators can

 * create, edit, delete categories and fill them with products
 * accept and edit incoming orders
 * send newsletters
 * change the text or photos of the user interface
 * edit the list of bot administrators  

#### Customers can

 * add items or products to their cart
 * view current and completed orders
 * add or change delivery addresses and contacts

## easy deployment

Create a .env file in the root of the project, similar to .env.example  

```
bash
docker compose up
```

## environment and commands details

 * The bot can be deployed with the ENVIRONMENT parameter set to 'dev' or 'prod'

 * If ENVIRONMENT=prod admin interface is only available to users with the Telegram IDs that were passed to the ADMINS variable in the .env file

 * If ENVIRONMEN=prod, you must specify one value in the ADMINS variable: the Telegram ID of the first bot administrator

 * If ENVIRONMENT=dev, you have access to the /change_role command to switch between bot interfaces

 * The one-time command /add_data is always available, which fills the bot with demo data; the command works without feedback