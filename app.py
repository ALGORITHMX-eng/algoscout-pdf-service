import os
import json
import subprocess
import tempfile
import uuid
from flask import Flask, request, jsonify
from supabase import create_client

app = Flask(__name__)

SUPABASE_URL = os.environ.get("SUPABASE_URL")
SUPABASE_SERVICE_KEY = os.environ.get("SUPABASE_SERVICE_ROLE_KEY")
PDF_SERVICE_SECRET = os.environ.get("PDF_SERVICE_SECRET")

supabase = create_client(SUPABASE_URL, SUPABASE_SERVICE_KEY)

LATEX_TEMPLATE = r"""
\documentclass[10pt, letterpaper]{article}
\usepackage[top=0.5in, bottom=0.5in, left=0.6in, right=0.6in]{geometry}
\usepackage{hyperref}
\usepackage{enumitem}
\usepackage{titlesec}
\usepackage{fontawesome5}
\usepackage[T1]{fontenc}
\usepackage{lmodern}

\hypersetup{colorlinks=true, urlcolor=black}
\setlength{\parindent}{0pt}
\titleformat{\section}{\large\bfseries}{}{0em}{}[\titlerule]
\titlespacing{\section}{0pt}{8pt}{4pt}

\begin{document}

%% HEADER
\begin{center}
    {\LARGE \textbf{ {{- name -}} }}\\[4pt]
    \faEnvelope\ \href{mailto:{{ email }}}{{{ email }}} \quad
    \faPhone\ {{ phone }} \quad
    \faMapMarker\ {{ location }}
    {% if linkedin %}
    \quad \faLinkedin\ \href{ {{- linkedin -}} }{LinkedIn}
    {% endif %}
    {% if github %}
    \quad \faGithub\ \href{ {{- github -}} }{GitHub}
    {% endif %}
    {% if portfolio %}
    \quad \faGlobe\ \href{ {{- portfolio -}} }{Portfolio}
    {% endif %}
\end{center}

%% SUMMARY
\section{Professional Summary}
{{ summary }}

%% EXPERIENCE
\section{Experience}
{% for job in experience %}
\textbf{ {{- job.title -}} } \hfill {{ job.duration }}\\
\textit{ {{- job.company -}} }
\begin{itemize}[leftmargin=*, noitemsep, topsep=2pt]
{% for bullet in job.bullets %}
    \item {{ bullet }}
{% endfor %}
\end{itemize}
\vspace{4pt}
{% endfor %}

%% PROJECTS
{% if projects %}
\section{Projects}
{% for project in projects %}
\textbf{ {{- project.name -}} } --- \textit{ {{- project.description -}} }\\
\textit{Tech: {{ project.tech | join(', ') }}}
\vspace{4pt}

{% endfor %}
{% endif %}

%% SKILLS
\section{Skills}
{{ skills | join(' $\cdot$ ') }}

%% EDUCATION
\section{Education}
\textbf{ {{- education.degree -}} } \hfill {{ education.year }}\\
\textit{ {{- education.school -}} }

\end{document}
"""

def escape_latex(text):
    if not isinstance(text, str):
        return str(text)
    chars = {
        '&': r'\&', '%': r'\%', '$': r'\$', '#': r'\#',
        '_': r'\_', '{': r'\{', '}': r'\}', '~': r'\textasciitilde{}',
        '^': r'\^{}', '\\': r'\textbackslash{}',
    }
    for char, replacement in chars.items():
        text = text.replace(char, replacement)
    return text

def escape_dict(d):
    if isinstance(d, dict):
        return {k: escape_dict(v) for k, v in d.items()}
    elif isinstance(d, list):
        return [escape_dict(i) for i in d]
    elif isinstance(d, str):
        return escape_latex(d)
    return d

@app.route('/health', methods=['GET'])
def health():
    return jsonify({"status": "ok"})

@app.route('/generate-pdf', methods=['POST'])
def generate_pdf():
    # Verify secret
    secret = request.headers.get('X-PDF-Secret')
    if secret != PDF_SERVICE_SECRET:
        return jsonify({"error": "Unauthorized"}), 401

    try:
        data = request.json
        resume_json = data.get('resume_json')
        user_id = data.get('user_id')
        job_id = data.get('job_id')
        resume_id = data.get('resume_id')

        if not resume_json:
            return jsonify({"error": "resume_json required"}), 400

        # Escape all LaTeX special characters
        safe = escape_dict(resume_json)

        # Render LaTeX template
        from jinja2 import Environment
        env = Environment(
            block_start_string='{%',
            block_end_string='%}',
            variable_start_string='{{',
            variable_end_string='}}',
        )
        template = env.from_string(LATEX_TEMPLATE)
        latex_source = template.render(**safe)

        # Compile LaTeX to PDF
        with tempfile.TemporaryDirectory() as tmpdir:
            tex_file = os.path.join(tmpdir, 'resume.tex')
            pdf_file = os.path.join(tmpdir, 'resume.pdf')

            with open(tex_file, 'w', encoding='utf-8') as f:
                f.write(latex_source)

            # Run pdflatex twice for proper rendering
            for _ in range(2):
                result = subprocess.run(
                    ['pdflatex', '-interaction=nonstopmode', '-output-directory', tmpdir, tex_file],
                    capture_output=True, text=True, timeout=30
                )

            if not os.path.exists(pdf_file):
                return jsonify({
                    "error": "PDF generation failed",
                    "latex_log": result.stdout[-2000:]
                }), 500

            # Upload to Supabase Storage
            with open(pdf_file, 'rb') as f:
                pdf_bytes = f.read()

            file_path = f"{user_id}/{job_id or uuid.uuid4()}/resume.pdf"

            supabase.storage.from_('resumes').upload(
                file_path,
                pdf_bytes,
                {"content-type": "application/pdf", "upsert": "true"}
            )

            # Get public URL
            public_url = supabase.storage.from_('resumes').get_public_url(file_path)

            # Update resume record
            if resume_id:
                supabase.table('resumes').update({
                    'pdf_url': public_url,
                    'latex_source': latex_source
                }).eq('id', resume_id).execute()

            return jsonify({
                "success": True,
                "pdf_url": public_url
            })

    except Exception as e:
        return jsonify({"error": str(e)}), 500

if __name__ == '__main__':
    port = int(os.environ.get('PORT', 5000))
    app.run(host='0.0.0.0', port=port)