# Paired manuscript concordance

## Evidence overview

[Current and earlier trials](trials/README.md) · [Line excerpts](trials/lines.jpg) · [Original task files](https://github.com/cdb342/vision-last-exam/tree/f48e887daab91f8e6400fd2363e8247560eea8fe/tasks/comm-arabic-concordance-001)

## Sources and simulation

Aḥmad ibn Yaḥyá al-Wansharīsī, al-Miʿyār al-Muʿrib, 1786 copy, BULAC MS.ARA.1943. [BiNA catalog](https://bina.bulac.fr/s/bina/ark:/73193/b5x6qh) lists both public domain status and the [Public Domain Mark 1.0](https://creativecommons.org/publicdomain/mark/1.0/). [IIIF manifest](https://bina.bulac.fr/iiif/2/150393/manifest) independently records the mark for this item. The virtual sheet uses grayscale page crops. Only the composite JPEG is supplied to the solver. No letters were inserted or painted out.

GIS MOMM, DISTAM, Calfa and BULAC. [RASAM 2](https://github.com/calfa-co/rasam-dataset/tree/c670eb6e6b3292899873d8b98c6575b8defce96f) · [image mapping](https://github.com/calfa-co/rasam-dataset/blob/c670eb6e6b3292899873d8b98c6575b8defce96f/list-images.tsv) · [Apache License 2.0 for the annotation project](https://github.com/calfa-co/rasam-dataset/blob/c670eb6e6b3292899873d8b98c6575b8defce96f/LICENSE). The annotation files remain unmodified. The generator extracts their main-text lines, normalizes spelling for searching and converts matches to line numbers for a new paired index.

* BULAC_MS_ARA_1943_180478 · [311387.jpg](https://bina.bulac.fr/iiif/2/311387/full/2200,3147/0/default.jpg) · [311387.xml](https://raw.githubusercontent.com/calfa-co/rasam-dataset/c670eb6e6b3292899873d8b98c6575b8defce96f/page/rasam2/BULAC_MS_ARA_1943_180478.xml)
* BULAC_MS_ARA_1943_180479 · [311388.jpg](https://bina.bulac.fr/iiif/2/311388/full/3550,5100/0/default.jpg) · [311388.xml](https://raw.githubusercontent.com/calfa-co/rasam-dataset/c670eb6e6b3292899873d8b98c6575b8defce96f/page/rasam2/BULAC_MS_ARA_1943_180479.xml)

The two source crops are the original V1 task files A.jpg and B.jpg. To recreate them from the linked scans use Pillow 11.3.0, crop half-open rectangles (545,158,2095,2708) and (180,357,2600,4421), convert to L and resize to (1550,2550) and (1573,2642), respectively, with Lanczos. Save JPEG at quality 74 with optimize=True. No historical recto-verso relationship is claimed. Opposite-page ink, pairing, physical position, exposure, rotations and camera jitter are simulated. The 35 lines on each side are the MainZone of each corresponding PAGE file.

Use a directory INPUT containing A.jpg, B.jpg, 311387.xml and 311388.xml. The named SHA-256 digests follow.

* B.jpg 457d5e6132b76ab9a4cdffa8c6c7a3e95b02552d675f613f6747ebb329e7d914
* A.jpg 9283c0b934085edfdcdb95e1bba4a2aca2d2d6ff19053bf2b0403ad73224692f
* 311387.xml 55b553a8b349c3d8739140a25efe638a37d9f0801e77664fcd3a71beef8b6e98
* 311388.xml bfe61e1ed4c93280e76bbefa47473d68d8bc9322374b45d8fab7e71b17e38ad0

Run from the task root in an authoring environment with Python 3.11, OpenCV 4.13.0 and NumPy 2.4.3. Use a fresh output directory. The solver has no use for the XML, generator or stored positions. The line audits use the external XML. Their agreement verifies the conversion of scholarly transcriptions, not fresh human reading of the image.

```
python3.11 authoring/generate.py INPUT OUTPUT
cmp OUTPUT/folio.jpg environment/assets/folio.jpg
cmp OUTPUT/layout.json authoring/layout.json
python3.11 authoring/index.py INPUT
python3.11 authoring/verify_index.py INPUT
mkdir -p cpu
c++ -std=c++17 -O3 -shared -fPIC authoring/relax.cpp -o cpu/blocks.so
python3.11 authoring/orient.py environment/assets
```

On macOS use -dynamiclib in place of -shared -fPIC. The reconstruction exploits mirrored ink and then optimizes continuity at adjoining edges on the two faces simultaneously. This demonstrates a solution on the supplied image. Mathematical uniqueness has not been proved. The first 14 queries reproduce the prior list. Additional queries cover remaining shared normalized words of length at least six selected at design time. Each query is matched within a single line. The exact-match pilot required all 104 associations. This revision retains the original allowance of two missing or extra associations across the whole index. No allowance applies to the register.

## RASAM annotation license

```
                                 Apache License
                           Version 2.0, January 2004
                        http://www.apache.org/licenses/

   TERMS AND CONDITIONS FOR USE, REPRODUCTION, AND DISTRIBUTION

   1. Definitions.

      "License" shall mean the terms and conditions for use, reproduction,
      and distribution as defined by Sections 1 through 9 of this document.

      "Licensor" shall mean the copyright owner or entity authorized by
      the copyright owner that is granting the License.

      "Legal Entity" shall mean the union of the acting entity and all
      other entities that control, are controlled by, or are under common
      control with that entity. For the purposes of this definition,
      "control" means (i) the power, direct or indirect, to cause the
      direction or management of such entity, whether by contract or
      otherwise, or (ii) ownership of fifty percent (50%) or more of the
      outstanding shares, or (iii) beneficial ownership of such entity.

      "You" (or "Your") shall mean an individual or Legal Entity
      exercising permissions granted by this License.

      "Source" form shall mean the preferred form for making modifications,
      including but not limited to software source code, documentation
      source, and configuration files.

      "Object" form shall mean any form resulting from mechanical
      transformation or translation of a Source form, including but
      not limited to compiled object code, generated documentation,
      and conversions to other media types.

      "Work" shall mean the work of authorship, whether in Source or
      Object form, made available under the License, as indicated by a
      copyright notice that is included in or attached to the work
      (an example is provided in the Appendix below).

      "Derivative Works" shall mean any work, whether in Source or Object
      form, that is based on (or derived from) the Work and for which the
      editorial revisions, annotations, elaborations, or other modifications
      represent, as a whole, an original work of authorship. For the purposes
      of this License, Derivative Works shall not include works that remain
      separable from, or merely link (or bind by name) to the interfaces of,
      the Work and Derivative Works thereof.

      "Contribution" shall mean any work of authorship, including
      the original version of the Work and any modifications or additions
      to that Work or Derivative Works thereof, that is intentionally
      submitted to Licensor for inclusion in the Work by the copyright owner
      or by an individual or Legal Entity authorized to submit on behalf of
      the copyright owner. For the purposes of this definition, "submitted"
      means any form of electronic, verbal, or written communication sent
      to the Licensor or its representatives, including but not limited to
      communication on electronic mailing lists, source code control systems,
      and issue tracking systems that are managed by, or on behalf of, the
      Licensor for the purpose of discussing and improving the Work, but
      excluding communication that is conspicuously marked or otherwise
      designated in writing by the copyright owner as "Not a Contribution."

      "Contributor" shall mean Licensor and any individual or Legal Entity
      on behalf of whom a Contribution has been received by Licensor and
      subsequently incorporated within the Work.

   2. Grant of Copyright License. Subject to the terms and conditions of
      this License, each Contributor hereby grants to You a perpetual,
      worldwide, non-exclusive, no-charge, royalty-free, irrevocable
      copyright license to reproduce, prepare Derivative Works of,
      publicly display, publicly perform, sublicense, and distribute the
      Work and such Derivative Works in Source or Object form.

   3. Grant of Patent License. Subject to the terms and conditions of
      this License, each Contributor hereby grants to You a perpetual,
      worldwide, non-exclusive, no-charge, royalty-free, irrevocable
      (except as stated in this section) patent license to make, have made,
      use, offer to sell, sell, import, and otherwise transfer the Work,
      where such license applies only to those patent claims licensable
      by such Contributor that are necessarily infringed by their
      Contribution(s) alone or by combination of their Contribution(s)
      with the Work to which such Contribution(s) was submitted. If You
      institute patent litigation against any entity (including a
      cross-claim or counterclaim in a lawsuit) alleging that the Work
      or a Contribution incorporated within the Work constitutes direct
      or contributory patent infringement, then any patent licenses
      granted to You under this License for that Work shall terminate
      as of the date such litigation is filed.

   4. Redistribution. You may reproduce and distribute copies of the
      Work or Derivative Works thereof in any medium, with or without
      modifications, and in Source or Object form, provided that You
      meet the following conditions:

      (a) You must give any other recipients of the Work or
          Derivative Works a copy of this License; and

      (b) You must cause any modified files to carry prominent notices
          stating that You changed the files; and

      (c) You must retain, in the Source form of any Derivative Works
          that You distribute, all copyright, patent, trademark, and
          attribution notices from the Source form of the Work,
          excluding those notices that do not pertain to any part of
          the Derivative Works; and

      (d) If the Work includes a "NOTICE" text file as part of its
          distribution, then any Derivative Works that You distribute must
          include a readable copy of the attribution notices contained
          within such NOTICE file, excluding those notices that do not
          pertain to any part of the Derivative Works, in at least one
          of the following places: within a NOTICE text file distributed
          as part of the Derivative Works; within the Source form or
          documentation, if provided along with the Derivative Works; or,
          within a display generated by the Derivative Works, if and
          wherever such third-party notices normally appear. The contents
          of the NOTICE file are for informational purposes only and
          do not modify the License. You may add Your own attribution
          notices within Derivative Works that You distribute, alongside
          or as an addendum to the NOTICE text from the Work, provided
          that such additional attribution notices cannot be construed
          as modifying the License.

      You may add Your own copyright statement to Your modifications and
      may provide additional or different license terms and conditions
      for use, reproduction, or distribution of Your modifications, or
      for any such Derivative Works as a whole, provided Your use,
      reproduction, and distribution of the Work otherwise complies with
      the conditions stated in this License.

   5. Submission of Contributions. Unless You explicitly state otherwise,
      any Contribution intentionally submitted for inclusion in the Work
      by You to the Licensor shall be under the terms and conditions of
      this License, without any additional terms or conditions.
      Notwithstanding the above, nothing herein shall supersede or modify
      the terms of any separate license agreement you may have executed
      with Licensor regarding such Contributions.

   6. Trademarks. This License does not grant permission to use the trade
      names, trademarks, service marks, or product names of the Licensor,
      except as required for reasonable and customary use in describing the
      origin of the Work and reproducing the content of the NOTICE file.

   7. Disclaimer of Warranty. Unless required by applicable law or
      agreed to in writing, Licensor provides the Work (and each
      Contributor provides its Contributions) on an "AS IS" BASIS,
      WITHOUT WARRANTIES OR CONDITIONS OF ANY KIND, either express or
      implied, including, without limitation, any warranties or conditions
      of TITLE, NON-INFRINGEMENT, MERCHANTABILITY, or FITNESS FOR A
      PARTICULAR PURPOSE. You are solely responsible for determining the
      appropriateness of using or redistributing the Work and assume any
      risks associated with Your exercise of permissions under this License.

   8. Limitation of Liability. In no event and under no legal theory,
      whether in tort (including negligence), contract, or otherwise,
      unless required by applicable law (such as deliberate and grossly
      negligent acts) or agreed to in writing, shall any Contributor be
      liable to You for damages, including any direct, indirect, special,
      incidental, or consequential damages of any character arising as a
      result of this License or out of the use or inability to use the
      Work (including but not limited to damages for loss of goodwill,
      work stoppage, computer failure or malfunction, or any and all
      other commercial damages or losses), even if such Contributor
      has been advised of the possibility of such damages.

   9. Accepting Warranty or Additional Liability. While redistributing
      the Work or Derivative Works thereof, You may choose to offer,
      and charge a fee for, acceptance of support, warranty, indemnity,
      or other liability obligations and/or rights consistent with this
      License. However, in accepting such obligations, You may act only
      on Your own behalf and on Your sole responsibility, not on behalf
      of any other Contributor, and only if You agree to indemnify,
      defend, and hold each Contributor harmless for any liability
      incurred by, or claims asserted against, such Contributor by reason
      of your accepting any such warranty or additional liability.

   END OF TERMS AND CONDITIONS

   APPENDIX: How to apply the Apache License to your work.

      To apply the Apache License to your work, attach the following
      boilerplate notice, with the fields enclosed by brackets "[]"
      replaced with your own identifying information. (Don't include
      the brackets!)  The text should be enclosed in the appropriate
      comment syntax for the file format. We also recommend that a
      file or class name and description of purpose be included on the
      same "printed page" as the copyright notice for easier
      identification within third-party archives.

   Copyright [yyyy] [name of copyright owner]

   Licensed under the Apache License, Version 2.0 (the "License");
   you may not use this file except in compliance with the License.
   You may obtain a copy of the License at

       http://www.apache.org/licenses/LICENSE-2.0

   Unless required by applicable law or agreed to in writing, software
   distributed under the License is distributed on an "AS IS" BASIS,
   WITHOUT WARRANTIES OR CONDITIONS OF ANY KIND, either express or implied.
   See the License for the specific language governing permissions and
   limitations under the License.

```

## Source-side cross-check

Run `python3.11 authoring/source_check.py environment/assets INPUT` with the two original crops. Each of the 512 photographs independently selects its highest normalized correlation among both full source pages and both possible orientations. All 512 winners are distinct in physical page coordinates. All positions and rotation flags agree with the pixel-only reconstruction. The smallest winner-to-runner-up correlation gap is 0.237. This cross-check uses privileged source material only to audit the simulation. It is separate from the solve using the public input.
