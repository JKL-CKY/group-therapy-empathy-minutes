import os
import smtplib
import logging
from email.mime.text import MIMEText
from email.mime.multipart import MIMEMultipart
from datetime import datetime
from dotenv import load_dotenv
import markdown

load_dotenv()
logger = logging.getLogger(__name__)


class EmailSender:
    def __init__(self):
        self.smtp_host = os.getenv("SMTP_HOST", "smtp.gmail.com")
        self.smtp_port = int(os.getenv("SMTP_PORT", "587"))
        self.smtp_user = os.getenv("SMTP_USER")
        self.smtp_password = os.getenv("SMTP_PASSWORD")
        self.facilitator_email = os.getenv("FACILITATOR_EMAIL")

    async def send_summary(
        self,
        summary_content: str,
        session_data: dict,
        emotion_tags: list
    ) -> bool:
        if not all([self.smtp_host, self.smtp_user, self.smtp_password, self.facilitator_email]):
            logger.warning("Email configuration incomplete. Skipping email send.")
            logger.info("Summary content would be:")
            logger.info(summary_content)
            return False

        try:
            msg = MIMEMultipart("alternative")
            msg["Subject"] = f"[团体心理辅导] 共情纪要 - {session_data.get('title', '未命名')}"
            msg["From"] = self.smtp_user
            msg["To"] = self.facilitator_email

            html_content = self._render_html(summary_content, session_data, emotion_tags)
            plain_content = self._render_plain(summary_content, session_data, emotion_tags)

            msg.attach(MIMEText(plain_content, "plain", "utf-8"))
            msg.attach(MIMEText(html_content, "html", "utf-8"))

            with smtplib.SMTP(self.smtp_host, self.smtp_port) as server:
                server.starttls()
                server.login(self.smtp_user, self.smtp_password)
                server.send_message(msg)

            logger.info(f"Summary email sent to {self.facilitator_email}")
            return True

        except Exception as e:
            logger.error(f"Failed to send email: {e}")
            return False

    def _render_html(self, summary_content: str, session_data: dict, emotion_tags: list) -> str:
        html_body = markdown.markdown(summary_content)

        tags_html = " ".join(
            f'<span style="display:inline-block;background:#e3f2fd;color:#1565c0;padding:4px 12px;border-radius:12px;margin:2px;font-size:12px;">#{tag}</span>'
            for tag in emotion_tags
        )

        html = f"""
        <!DOCTYPE html>
        <html lang="zh-CN">
        <head>
            <meta charset="UTF-8">
            <title>团体心理辅导共情纪要</title>
            <style>
                body {{ font-family: -apple-system, BlinkMacSystemFont, 'Segoe UI', Roboto, sans-serif; line-height: 1.6; color: #333; max-width: 800px; margin: 0 auto; padding: 20px; }}
                .header {{ background: linear-gradient(135deg, #667eea 0%, #764ba2 100%); color: white; padding: 30px; border-radius: 10px; margin-bottom: 30px; }}
                .header h1 {{ margin: 0; font-size: 24px; }}
                .header .meta {{ opacity: 0.9; margin-top: 10px; font-size: 14px; }}
                .tags {{ margin: 20px 0; }}
                .content {{ background: #f9f9f9; padding: 30px; border-radius: 10px; }}
                .content h1, .content h2, .content h3 {{ color: #333; }}
                .privacy-notice {{ background: #fff3cd; border-left: 4px solid #ffc107; padding: 15px; margin-top: 30px; border-radius: 5px; font-size: 14px; }}
                .footer {{ text-align: center; color: #999; font-size: 12px; margin-top: 30px; }}
            </style>
        </head>
        <body>
            <div class="header">
                <h1>🌸 团体心理辅导共情纪要</h1>
                <div class="meta">
                    {session_data.get('title', '未命名')}<br>
                    带领者: {session_data.get('facilitator', '未知')}<br>
                    生成时间: {datetime.now().strftime('%Y年%m月%d日 %H:%M')}
                </div>
            </div>

            <div class="tags">
                {tags_html}
            </div>

            <div class="content">
                {html_body}
            </div>

            <div class="privacy-notice">
                <strong>🔒 隐私保护声明:</strong> 本纪要仅发送给带领老师，所有成员信息已匿名化处理。请妥善保管，严禁转发给其他成员或第三方。
            </div>

            <div class="footer">
                本纪要由共情纪要系统自动生成<br>
                保护成员隐私 · 促进团体成长
            </div>
        </body>
        </html>
        """
        return html

    def _render_plain(self, summary_content: str, session_data: dict, emotion_tags: list) -> str:
        plain = f"""🌸 团体心理辅导共情纪要
{'='*40}

标题: {session_data.get('title', '未命名')}
带领者: {session_data.get('facilitator', '未知')}
生成时间: {datetime.now().strftime('%Y-%m-%d %H:%M')}

情绪标签: {', '.join(emotion_tags)}

{summary_content}

{'='*40}
🔒 隐私保护声明: 本纪要仅发送给带领老师，所有成员信息已匿名化处理。
请妥善保管，严禁转发给其他成员或第三方。
"""
        return plain
