from odoo.tests import TransactionCase, tagged

EMAIL = """Return-Path: <bounce@example.com>
From: {sender}
To: helpdesk@example.com, {to}
Cc: {cc}
Subject: Hidden ticket
Message-ID: <hidden-followers@example.com>
Date: Fri, 10 Aug 2012 14:16:26 +0000
Content-Type: text/plain; charset="UTF-8"

Hello
"""


@tagged("post_install", "-at_install")
class TestHiddenMailFollowers(TransactionCase):
    @classmethod
    def setUpClass(cls):
        super().setUpClass()
        cls.sender, cls.to, cls.cc = cls.env["res.partner"].create(
            [
                {"name": name, "email": f"hidden-{name}@example.com"}
                for name in ("sender", "to", "cc")
            ]
        )

    def _receive(self, sender):
        email = EMAIL.format(sender=sender, to=self.to.email, cc=self.cc.email)
        ticket_id = self.env["mail.thread"].message_process("helpdesk.ticket", email)
        return self.env["helpdesk.ticket"].browse(ticket_id)

    def test_known_sender(self):
        ticket = self._receive(self.sender.email)
        self.assertEqual(ticket.partner_id, self.sender)
        self.assertEqual(ticket.partner_email, self.sender.email)
        self.assertIn(self.sender, ticket.message_partner_ids)
        self.assertIn(self.cc, ticket.message_partner_ids)
        self.assertNotIn(self.to, ticket.message_partner_ids)

    def test_unknown_sender(self):
        ticket = self._receive("hidden-nobody@example.com")
        self.assertFalse(ticket.partner_id)
        self.assertEqual(ticket.partner_email, "hidden-nobody@example.com")
        self.assertEqual(ticket.message_partner_ids, self.cc)
