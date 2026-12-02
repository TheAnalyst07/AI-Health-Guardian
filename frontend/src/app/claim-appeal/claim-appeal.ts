import { Component, inject, signal } from '@angular/core';
import { HttpClient } from '@angular/common/http';
import { FormsModule } from '@angular/forms';

type ClaimStatus =
  | 'rejected'
  | 'partially_approved'
  | 'approved'
  | 'pending'
  | 'unknown';

type DownloadFormat = 'pdf' | 'txt';

interface DisputedDeduction {
  reason: string;
  amount: number | null;
  explanation: string;
}

interface ClaimAppealRequest {
  claim_number: string;
  policy_number: string;
  insurance_company: string;
  claim_status: ClaimStatus;
  decision_date: string | null;
  claim_amount: number | null;
  approved_amount: number | null;
  deducted_amount: number | null;
  policyholder_name: string;
  patient_name: string | null;
  email: string | null;
  phone: string | null;
  appeal_reason: string;
  rejection_reason: string | null;
  requested_resolution: string;
  additional_explanation: string | null;
  supporting_documents: string[];
  relevant_policy_clauses: string[];
  disputed_deductions: DisputedDeduction[];
}

interface ClaimAppealResponse {
  claim_number: string;
  appeal_type: string;
  appeal_letter: string;
  supporting_documents: string[];
  clarification_questions: string[];
  warnings: string[];
  generated_at: string;
  message: string;
  disclaimer: string;
}

@Component({
  selector: 'app-claim-appeal',
  standalone: true,
  imports: [FormsModule],
  templateUrl: './claim-appeal.html',
  styleUrl: './claim-appeal.scss'
})
export class ClaimAppeal {

  private readonly http = inject(HttpClient);

  private readonly apiUrl =
    'http://localhost:8000/claim-appeal';

  // Claim information
  claimNumber = '';
  policyNumber = '';
  insuranceCompany = '';

  claimStatus: ClaimStatus = 'partially_approved';

  decisionDate = '';

  // Financial information
  claimAmount: number | null = null;
  approvedAmount: number | null = null;
  deductedAmount: number | null = null;

  // Policyholder information
  policyholderName = '';
  patientName = '';
  email = '';
  phone = '';

  // Appeal information
  appealReason = '';
  rejectionReason = '';
  requestedResolution = '';
  additionalExplanation = '';

  // Dynamic lists
  disputedDeductions: DisputedDeduction[] = [];
  supportingDocuments: string[] = [];
  policyClauses: string[] = [];

  newSupportingDocument = '';
  newPolicyClause = '';

  // UI state
  isGenerating = signal(false);
  errorMessage = signal('');
  successMessage = signal('');
  result = signal<ClaimAppealResponse | null>(null);
  copyMessage = signal('');

  // Download state
  isDownloadingPdf = signal(false);
  isDownloadingTxt = signal(false);
  downloadError = signal('');

  claimStatuses: {
    value: ClaimStatus;
    label: string;
  }[] = [
    { value: 'rejected', label: 'Rejected' },
    { value: 'partially_approved', label: 'Partially Approved' },
    { value: 'approved', label: 'Approved' },
    { value: 'pending', label: 'Pending' },
    { value: 'unknown', label: 'Unknown' }
  ];

  // =====================================================
  // CLEAR PREVIOUS RESULTS
  // =====================================================

  clearPreviousResult(): void {
    this.result.set(null);
    this.errorMessage.set('');
    this.successMessage.set('');
    this.copyMessage.set('');
    this.downloadError.set('');
  }

  // =====================================================
  // DISPUTED DEDUCTIONS
  // =====================================================

  addDeduction(): void {

    if (
      this.isGenerating() ||
      this.disputedDeductions.length >= 30
    ) {
      return;
    }

    this.disputedDeductions = [
      ...this.disputedDeductions,
      {
        reason: '',
        amount: null,
        explanation: ''
      }
    ];

    this.clearPreviousResult();
  }

  removeDeduction(index: number): void {

    if (this.isGenerating()) {
      return;
    }

    this.disputedDeductions =
      this.disputedDeductions.filter(
        (_, currentIndex) => currentIndex !== index
      );

    this.clearPreviousResult();
  }

  // =====================================================
  // SUPPORTING DOCUMENTS
  // =====================================================

  addSupportingDocument(): void {

    if (this.isGenerating()) {
      return;
    }

    const name = this.newSupportingDocument.trim();

    if (
      !name ||
      name.length > 1000 ||
      this.supportingDocuments.length >= 30
    ) {
      return;
    }

    const exists = this.supportingDocuments.some(
      item => item.toLowerCase() === name.toLowerCase()
    );

    if (exists) {
      return;
    }

    this.supportingDocuments = [
      ...this.supportingDocuments,
      name
    ];

    this.newSupportingDocument = '';
    this.clearPreviousResult();
  }

  removeSupportingDocument(index: number): void {

    if (this.isGenerating()) {
      return;
    }

    this.supportingDocuments =
      this.supportingDocuments.filter(
        (_, currentIndex) => currentIndex !== index
      );

    this.clearPreviousResult();
  }

  // =====================================================
  // POLICY CLAUSES
  // =====================================================

  addPolicyClause(): void {

    if (this.isGenerating()) {
      return;
    }

    const clause = this.newPolicyClause.trim();

    if (
      !clause ||
      clause.length > 1000 ||
      this.policyClauses.length >= 20
    ) {
      return;
    }

    const exists = this.policyClauses.some(
      item => item.toLowerCase() === clause.toLowerCase()
    );

    if (exists) {
      return;
    }

    this.policyClauses = [
      ...this.policyClauses,
      clause
    ];

    this.newPolicyClause = '';
    this.clearPreviousResult();
  }

  removePolicyClause(index: number): void {

    if (this.isGenerating()) {
      return;
    }

    this.policyClauses = this.policyClauses.filter(
      (_, currentIndex) => currentIndex !== index
    );

    this.clearPreviousResult();
  }

  // =====================================================
  // FORM VALIDATION
  // =====================================================

  isFormValid(): boolean {

    const requiredValid =
      this.claimNumber.trim().length > 0 &&
      this.policyNumber.trim().length > 0 &&
      this.insuranceCompany.trim().length > 0 &&
      this.policyholderName.trim().length > 0 &&
      this.appealReason.trim().length >= 10 &&
      this.requestedResolution.trim().length >= 5;

    const amountsValid = [
      this.claimAmount,
      this.approvedAmount,
      this.deductedAmount
    ].every(
      amount =>
        amount === null ||
        (
          Number.isFinite(amount) &&
          amount >= 0
        )
    );

    const deductionsValid =
      this.disputedDeductions.every(
        deduction =>
          deduction.reason.trim().length > 0 &&
          (
            deduction.amount === null ||
            (
              Number.isFinite(deduction.amount) &&
              deduction.amount >= 0
            )
          )
      );

    return (
      requiredValid &&
      amountsValid &&
      deductionsValid
    );
  }

  private optionalText(value: string): string | null {
    return value.trim() || null;
  }

  // =====================================================
  // BUILD API REQUEST
  // =====================================================

  private buildRequest(): ClaimAppealRequest {

    return {
      claim_number: this.claimNumber.trim(),
      policy_number: this.policyNumber.trim(),
      insurance_company: this.insuranceCompany.trim(),
      claim_status: this.claimStatus,

      decision_date: this.optionalText(this.decisionDate),

      claim_amount: this.claimAmount,
      approved_amount: this.approvedAmount,
      deducted_amount: this.deductedAmount,

      policyholder_name: this.policyholderName.trim(),
      patient_name: this.optionalText(this.patientName),
      email: this.optionalText(this.email),
      phone: this.optionalText(this.phone),

      appeal_reason: this.appealReason.trim(),
      rejection_reason: this.optionalText(this.rejectionReason),
      requested_resolution: this.requestedResolution.trim(),
      additional_explanation: this.optionalText(
        this.additionalExplanation
      ),

      supporting_documents: [...this.supportingDocuments],
      relevant_policy_clauses: [...this.policyClauses],

      disputed_deductions: this.disputedDeductions.map(
        deduction => ({
          reason: deduction.reason.trim(),
          amount: deduction.amount,
          explanation: deduction.explanation.trim()
        })
      )
    };
  }

  // =====================================================
  // GENERATE APPEAL LETTER
  // =====================================================

  generateAppeal(): void {

    if (this.isGenerating()) {
      return;
    }

    if (!this.isFormValid()) {
      this.errorMessage.set(
        'Please complete all required fields and check the amounts.'
      );
      return;
    }

    this.isGenerating.set(true);
    this.clearPreviousResult();

    this.http.post<ClaimAppealResponse>(
      `${this.apiUrl}/analyze`,
      this.buildRequest()
    ).subscribe({

      next: response => {
        this.result.set(response);
        this.successMessage.set(response.message);
        this.isGenerating.set(false);
      },

      error: error => {

        const detail = error.error?.detail;

        this.errorMessage.set(
          typeof detail === 'string'
            ? detail
            : 'Unable to generate the appeal letter.'
        );

        this.isGenerating.set(false);
      }
    });
  }

  // =====================================================
  // COPY LETTER
  // =====================================================

  async copyAppealLetter(): Promise<void> {

    const response = this.result();

    if (!response) {
      return;
    }

    try {

      await navigator.clipboard.writeText(
        response.appeal_letter
      );

      this.copyMessage.set(
        'Appeal letter copied to clipboard.'
      );

    } catch {

      this.copyMessage.set(
        'Unable to copy automatically. Please select and copy the letter.'
      );
    }
  }

  // =====================================================
  // DOWNLOAD PDF OR TXT
  // =====================================================

  private downloadAppeal(format: DownloadFormat): void {

    const response = this.result();

    if (
      !response ||
      this.isDownloadingPdf() ||
      this.isDownloadingTxt()
    ) {
      return;
    }

    if (format === 'pdf') {
      this.isDownloadingPdf.set(true);
    } else {
      this.isDownloadingTxt.set(true);
    }

    this.downloadError.set('');

    const request = {
      appeal_letter: response.appeal_letter,
      disclaimer: response.disclaimer
    };

    this.http.post(
      `${this.apiUrl}/download-${format}`,
      request,
      {
        responseType: 'blob'
      }
    ).subscribe({

      next: blob => {

        const expectedMimeType =
          format === 'pdf'
            ? 'application/pdf'
            : 'text/plain';

        if (
          blob.size === 0 ||
          !blob.type.toLowerCase().startsWith(expectedMimeType)
        ) {
          this.downloadError.set(
            'The server returned an invalid download.'
          );

          this.finishDownload(format);
          return;
        }

        const url = URL.createObjectURL(blob);

        const link = document.createElement('a');

        link.href = url;

        link.download =
          `AI_Health_Guardian_Appeal_Letter.${format}`;

        document.body.appendChild(link);

        link.click();

        document.body.removeChild(link);

        setTimeout(() => {
          URL.revokeObjectURL(url);
        }, 1000);

        this.finishDownload(format);
      },

      error: () => {

        this.downloadError.set(
          `Unable to download the ${format.toUpperCase()} appeal letter.`
        );

        this.finishDownload(format);
      }
    });
  }

  private finishDownload(format: DownloadFormat): void {

    if (format === 'pdf') {
      this.isDownloadingPdf.set(false);
    } else {
      this.isDownloadingTxt.set(false);
    }
  }

  downloadAppealPdf(): void {
    this.downloadAppeal('pdf');
  }

  downloadAppealTxt(): void {
    this.downloadAppeal('txt');
  }

  // =====================================================
  // DISPLAY HELPERS
  // =====================================================

  getAppealTypeLabel(type: string): string {

    switch (type) {
      case 'rejection_reconsideration':
        return 'Rejection Reconsideration';

      case 'partial_approval_review':
        return 'Partial Approval Review';

      case 'approved_claim_clarification':
        return 'Approved Claim Clarification';

      case 'pending_claim_follow_up':
        return 'Pending Claim Follow-up';

      default:
        return 'Claim Status Clarification';
    }
  }

  formatCurrency(amount: number | null): string {

    if (amount === null) {
      return 'Not provided';
    }

    return new Intl.NumberFormat('en-IN', {
      style: 'currency',
      currency: 'INR'
    }).format(amount);
  }
}