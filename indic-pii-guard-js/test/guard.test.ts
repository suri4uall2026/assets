import assert from "node:assert/strict";
import { test } from "node:test";

import { guardedChat, guardedChatStream, PIIGuard, StreamUnmasker, Vault, validators as v } from "../src/index.js";

test("validators", () => {
  assert.equal(v.verhoeffCheckDigit("236"), "3");
  assert.ok(v.verhoeffValid("2363"));
  assert.ok(v.isPan("ABCPE1234F"));
  assert.ok(!v.isPan("ABCXE1234F"));
  assert.ok(v.isCard("4111 1111 1111 1111"));
  assert.ok(!v.isCard("4111 1111 1111 1112"));
  assert.ok(v.isIndianMobile("+91 98765 43210"));
  assert.ok(v.isVehicleReg("TS 09 EA 1234"));
  assert.ok(!v.isVehicleReg("XX 09 EA 1234"));
  const first14 = "07KAAPU8063N1Z";
  assert.ok(v.isGstin(first14 + v.gstinCheckChar(first14)));
});

test("round trip and consistent placeholders", () => {
  const g = new PIIGuard();
  const vault = new Vault();
  const a = g.mask("PAN ABCPE1234F, call 9876543210", vault);
  assert.equal(a.text, "PAN <PAN_1>, call <PHONE_1>");
  assert.equal(g.mask("again +91 98765 43210", vault).text, "again <PHONE_1>");
  assert.equal(g.unmask("Saved < PAN_1 >", vault), "Saved ABCPE1234F");
  assert.equal(PIIGuard.unmask("<PAN_9> stays", vault), "<PAN_9> stays");
});

test("redact mode and type filter", () => {
  assert.equal(new PIIGuard({ mode: "redact" }).mask("PAN ABCPE1234F").text, "PAN [PAN]");
  assert.deepEqual(
    new PIIGuard({ types: ["PAN"] }).detect("PAN ABCPE1234F call 9876543210").map((e) => e.type),
    ["PAN"],
  );
  assert.throws(() => new PIIGuard({ types: ["NOPE"] }));
});

test("stream unmasker restores split placeholders at every cut", () => {
  const vault = new Vault();
  new PIIGuard().mask("PAN ABCPE1234F", vault);
  const reply = "a<PAN_1>b";
  for (let cut = 0; cut <= reply.length; cut++) {
    const u = new StreamUnmasker(vault);
    const out = u.feed(reply.slice(0, cut)) + u.feed(reply.slice(cut)) + u.flush();
    assert.equal(out, "aABCPE1234Fb", `cut ${cut}`);
  }
  const u = new StreamUnmasker(new Vault());
  assert.equal(u.feed("if a < b then"), "if a < b then");
});

function fakeClient(reply: (body: any) => any) {
  const calls: any[] = [];
  return {
    calls,
    chat: {
      completions: {
        create: async (body: any) => {
          calls.push(body);
          return reply(body);
        },
      },
    },
  };
}

test("guardedChat masks the request and unmasks the reply", async () => {
  const client = fakeClient(() => ({ choices: [{ message: { content: "Noted <PAN_1>" } }] }));
  const { reply, raw } = await guardedChat(client, {
    model: "m",
    messages: [{ role: "user", content: [{ type: "text", text: "PAN ABCPE1234F" }, { type: "image_url" }] }],
  });
  assert.equal(client.calls[0].messages[0].content[0].text, "PAN <PAN_1>");
  assert.deepEqual(client.calls[0].messages[0].content[1], { type: "image_url" });
  assert.equal(reply, "Noted ABCPE1234F");
  assert.equal(raw.choices[0].message.content, "Noted <PAN_1>");
});

test("guardedChatStream restores split placeholders", async () => {
  const pieces = ["Saved ", "<PA", "N_1", ">", " ok"];
  const client = fakeClient((body) => {
    assert.equal(body.stream, true);
    return (async function* () {
      for (const p of pieces) yield { choices: [{ delta: { content: p } }] };
      yield { choices: [] };
    })();
  });
  let out = "";
  for await (const t of guardedChatStream(client, { model: "m", messages: [{ role: "user", content: "PAN ABCPE1234F" }] })) {
    assert.ok(!t.includes("<PA"));
    out += t;
  }
  assert.equal(out, "Saved ABCPE1234F ok");
});
