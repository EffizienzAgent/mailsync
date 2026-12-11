import uuid
from contextlib import contextmanager
from unittest.mock import patch

import frappe
from frappe.utils import add_days, now_datetime


def http_methods(fn):
	"""The HTTP methods frappe allows for a whitelisted function, as a set without QUERY.

	Newer frappe stores a tuple and adds QUERY wherever GET is allowed; older frappe keeps a list
	without QUERY. The set reads the same on both."""
	return set(frappe.allowed_http_methods_for_whitelisted_func[fn]) - {"QUERY"}


def unique(prefix):
	return f"{prefix} {uuid.uuid4().hex[:12]}"


def make_account(**fields):
	return frappe.get_doc(
		{
			"doctype": "Email Account",
			"email_account_name": unique("Mailbox"),
			"email_id": f"{unique('box').replace(' ', '')}@example.test",
			"email_server": "imap.example.test",
			"enable_incoming": 1,
			"use_imap": 1,
			"awaiting_password": 1,
			"imap_folder": [{"folder_name": "INBOX"}],
			**fields,
		}
	).insert(ignore_permissions=True)


def make_mail(account, message_id, days_ago=1, subject=None):
	return frappe.get_doc(
		{
			"doctype": "Communication",
			"communication_type": "Communication",
			"communication_medium": "Email",
			"sent_or_received": "Received",
			"subject": subject or message_id,
			"content": "Body",
			"sender": "customer@example.com",
			"email_account": account,
			"message_id": message_id,
			"communication_date": add_days(now_datetime(), -days_ago),
		}
	).insert(ignore_permissions=True)


@contextmanager
def hooks(name, methods):
	original = frappe.get_hooks

	def get_hooks(hook=None, *args, **kwargs):
		if hook == name:
			return list(methods)
		return original(hook, *args, **kwargs)

	with patch.object(frappe, "get_hooks", side_effect=get_hooks):
		yield


def make_user(accounts=(), roles=("Desk User",)):
	return (
		frappe.get_doc(
			{
				"doctype": "User",
				"email": f"{unique('user').replace(' ', '')}@example.test",
				"first_name": "Test",
				"send_welcome_email": 0,
				"roles": [{"role": role} for role in roles],
				"user_emails": [{"email_account": account} for account in accounts],
			}
		)
		.insert(ignore_permissions=True)
		.name
	)


def make_import(account, **fields):
	return frappe.get_doc({"doctype": "Mail Import", "email_account": account, **fields}).insert(
		ignore_permissions=True
	)


def make_contact(*emails, first_name="Jane", links=()):
	contact = frappe.get_doc(
		{
			"doctype": "Contact",
			"first_name": first_name,
			"last_name": unique("Doe"),
			"links": [{"link_doctype": doctype, "link_name": name} for doctype, name in links],
		}
	)
	for i, email in enumerate(emails):
		contact.add_email(email, is_primary=not i)
	return contact.insert(ignore_permissions=True).name
