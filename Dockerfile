FROM python:3.14-slim@sha256:03d49e06b761277805c529646a538515c22d7b1e2240fc62b704b0e027a2ae2e
WORKDIR /opt/skillveer/examples
WORKDIR /opt/skillveer
COPY --chmod=0644 LICENSE ./
COPY --chmod=0644 engine/skillveer.py engine/bundle.py engine/sv_doctor.py engine/sv_hooks.py engine/sv_codex.py engine/sv_passport.py ./
COPY --chmod=0644 examples/review.json examples/match.jsonl examples/web-v2.json examples/web-v2.jsonl ./examples/
USER 65532:65532
ENTRYPOINT ["python", "-ISB", "/opt/skillveer/skillveer.py"]
CMD ["doctor"]
