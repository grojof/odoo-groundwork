from odoo.tests import TransactionCase, new_test_user, tagged


@tagged("post_install", "-at_install")
class TestHiddenPartnerReply(TransactionCase):
    @classmethod
    def setUpClass(cls):
        super().setUpClass()
        cls.waiting, cls.answered = cls.env["helpdesk.ticket.stage"].create(
            [{"name": "Hidden waiting"}, {"name": "Hidden answered"}]
        )
        cls.team = cls.env["helpdesk.ticket.team"].create(
            {
                "name": "Hidden team",
                "autoupdate_ticket_stage": True,
                "autopupdate_src_stage_ids": [(6, 0, cls.waiting.ids)],
                "autopupdate_dest_stage_id": cls.answered.id,
            }
        )
        cls.customer = cls.env["res.partner"].create(
            {"name": "Hidden customer", "email": "hidden-customer@example.com"}
        )
        # An active employee owns the mail route: the sender is somebody else.
        cls.employee = new_test_user(
            cls.env, login="hidden-employee", email="hidden-employee@example.com"
        )

    def _stage_after(self, email_from, **values):
        ticket = self.env["helpdesk.ticket"].create(
            {
                "name": "Hidden",
                "description": "Hidden",
                "team_id": self.team.id,
                "partner_id": self.customer.id,
                **values,
            }
        )
        ticket.stage_id = self.waiting
        self.env["mail.thread"].change_ticket_status_via_mail(
            [("helpdesk.ticket", ticket.id, {}, self.employee.id, None)],
            {"email_from": email_from},
        )
        return ticket.stage_id

    def test_customer_answers(self):
        stage = self._stage_after(self.customer.email, partner_email=False)
        self.assertEqual(stage, self.answered)

    def test_customer_answers_from_ticket_email(self):
        stage = self._stage_after(
            "Me <hidden-other@example.com>", partner_email="hidden-other@example.com"
        )
        self.assertEqual(stage, self.answered)

    def test_somebody_else_answers(self):
        stage = self._stage_after("hidden-stranger@example.com")
        self.assertEqual(stage, self.waiting)
