---
type: how-to
title: "Reading the result"
description: "What each message of odoo-verify means, what to do with it, and what a person must still review."
---

# Reading the result

The last line is the answer:

| Last line | Meaning |
|---|---|
| `VERIFIED` | Every check passed. Now it is your turn to [review](#before-you-accept-the-change) |
| `passed, but this was only the quick check` | It is still missing the other modules and the upgrade. Ask for the full one |
| `FAILED` | The change has a problem. Claude should correct it, or explain to you why it cannot |
| `CANNOT VERIFY` | The check could not be made. See [If it does not start](getting-started.md#if-it-does-not-start) |

Each line above it starts with `ok`, `FAIL` or `review`. A `review` line does not stop the change, but someone has to
read it.

## What to do with a FAIL

Normally Claude solves these alone. This is what they mean:

| It says | What happens | What to do |
|---|---|---|
| **format** `… hooks failed` | The style checks of the repository find something they cannot correct alone | Correct what the lines below it say |
| **contract** `the contract says Odoo … and this is …` | You are testing with another version of Odoo | Use the right Odoo, or correct `odoo-project.toml` |
| **contract** `… is not in the add-ons path` | A module that this one needs is missing on your machine | Download it and add its folder to `addons_path` |
| **contract** `… is an Enterprise module and the project is Community` | The customer cannot install it | Do it without that module |
| **contract** `… has Python code, and Odoo Online does not run it` | The customer's Odoo would ignore it | Do it without Python code, or change the hosting |
| **versions** `raise its version` | On Odoo.sh, the customer would not get the change | Raise `version` in `__manifest__.py` |
| **versions** `leave the version at …` | The version went up without a migration, and your project does not want that | Put the version back |
| **versions** `migration … never runs` | The number of the migration does not match the version of the module | Make them match |
| **tests** or **dependents** `… problems` | Something does not install or a test fails. In `dependents`, it is in another module that uses this one | Correct the code. Only correct the test if it is the test that is wrong |
| **upgrade** `cannot be upgraded` | It works on a new database, but the customer's upgrade would stop with an error | Correct it, usually with a migration |
| **upgrade** `the data of … is lost` | The customers would lose what they had saved in that field | Move the data in a migration |
| **upgrade** `… is required and existing records have no value` | A new required field is empty in the records that already exist | Give them a value, with a default or a migration |

If losing some data is what you want, a person writes it in `accepted_loss`, in `odoo-project.toml`. The AI must not do
it by itself.

## What to do with a review

| It says | Why it matters |
|---|---|
| `no tests in …` | Nothing proves that this module does what it should. Ask for a test, or try it by hand |
| `NOT checked` or `NOT tested` | That part has not been proved. The line says what was missing |
| `… from Odoo` with warnings | Odoo complains but keeps working. Often it is something that a later version will no longer accept |
| `installed databases keep the old version of these noupdate records` | New customers get the change, and those who already have the module do not. If they need it too, ask for a migration |
| `data lost on purpose` | Someone accepted it in `accepted_loss`. Make sure that it is still what you want |
| `is no longer in the repository` | Deleting the code of a module does not uninstall it. Uninstall it first where it is in use |

## Before you accept the change

`odoo-verify` does not know what you wanted. Look at these four things:

1. **It does what you asked.** Try it in Odoo, or check that its tests describe your case.
2. **Who can do what.** Changes in `security/`, and each new `sudo()` in the code, which skips the permissions of the
   user.
3. **Only what you asked.** If there are files you did not expect, ask why.
4. **Migrations.** The upgrade is tested with Odoo's demo data. Try it first on a copy of the customer's database.

If you have doubts about 2 or 4, that is when to call someone who knows Odoo well.
